# -*- coding: utf-8 -*-
import json
import tempfile
import unittest
from pathlib import Path

from giants import report as rp

SAMPLE = "# 巨人报告：测试\n\n" + "判定：④ 差异化自研。先复用，再差异化，最后才自研。" * 4


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_creates_folder_and_meta(self):
        meta = rp.save_report("自动喂猫器", SAMPLE, slug="Cat Feeder!", data_dir=self.dir)
        self.assertRegex(meta["id"], r"^\d{8}-cat-feeder$")
        self.assertEqual(meta["slug"], "cat-feeder")
        self.assertEqual(meta["chars"], len(SAMPLE.strip()))
        folder = self.dir / "reports" / meta["id"]
        self.assertTrue((folder / "report.md").is_file())
        self.assertTrue((folder / "meta.json").is_file())
        saved = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["idea"], "自动喂猫器")
        self.assertEqual((folder / "report.md").read_text(encoding="utf-8").strip(), SAMPLE.strip())

    def test_same_slug_same_day_gets_suffix(self):
        a = rp.save_report("a", SAMPLE, slug="same", data_dir=self.dir)
        b = rp.save_report("b", SAMPLE, slug="same", data_dir=self.dir)
        self.assertNotEqual(a["id"], b["id"])
        self.assertTrue(b["id"].endswith("-2"))

    def test_slug_falls_back_to_idea_then_idea_word(self):
        meta = rp.save_report("完全中文的想法", SAMPLE, data_dir=self.dir)
        self.assertTrue(meta["id"].endswith("-idea"))
        meta2 = rp.save_report("My Cool Tool", SAMPLE, data_dir=self.dir)
        self.assertTrue(meta2["id"].endswith("-my-cool-tool"))

    def test_validation(self):
        with self.assertRaises(ValueError):
            rp.save_report("", SAMPLE, data_dir=self.dir)
        with self.assertRaises(ValueError):
            rp.save_report("idea", "too short", data_dir=self.dir)

    def test_list_and_read(self):
        a = rp.save_report("自动喂猫器", SAMPLE, slug="cat", data_dir=self.dir)
        b = rp.save_report("AI 背单词", SAMPLE, slug="vocab", data_dir=self.dir)
        listed = rp.list_reports(data_dir=self.dir)
        self.assertEqual({m["id"] for m in listed}, {a["id"], b["id"]})
        filtered = rp.list_reports(keyword="背单词", data_dir=self.dir)
        self.assertEqual([m["id"] for m in filtered], [b["id"]])
        limited = rp.list_reports(limit=1, data_dir=self.dir)
        self.assertEqual(len(limited), 1)
        meta, body, path = rp.read_report(a["id"], data_dir=self.dir)
        self.assertEqual(meta["idea"], "自动喂猫器")
        self.assertIn("巨人报告", body)
        self.assertTrue(path.endswith("report.md"))

    def test_read_rejects_bad_id_and_missing(self):
        with self.assertRaises(ValueError):
            rp.read_report("../../etc", data_dir=self.dir)
        with self.assertRaises(ValueError):
            rp.read_report("Upper", data_dir=self.dir)
        with self.assertRaises(FileNotFoundError):
            rp.read_report("20260101-missing", data_dir=self.dir)

    def test_list_on_empty_dir(self):
        self.assertEqual(rp.list_reports(data_dir=self.dir), [])


if __name__ == "__main__":
    unittest.main()
