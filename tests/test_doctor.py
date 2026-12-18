# -*- coding: utf-8 -*-
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from giants import doctor, giants_search as gs


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_offline_checks(self):
        with mock.patch.object(doctor, "resolve_data_dir", return_value=self.dir):
            report = doctor.run_doctor(probe=False)
        names = [c["name"] for c in report["checks"]]
        self.assertEqual(names[:4], ["python", "engine", "library", "github_token"])
        self.assertTrue(report["ok"])
        self.assertFalse(report["probe"])
        self.assertEqual(report["paths"]["dataDir"], str(self.dir))

    def test_library_failure_reported_with_fix(self):
        blocked = self.dir / "blocked"
        blocked.write_text("i am a file", encoding="utf-8")  # mkdir will fail
        with mock.patch.object(doctor, "resolve_data_dir", return_value=blocked):
            report = doctor.run_doctor(probe=False)
        self.assertFalse(report["ok"])
        lib = [c for c in report["checks"] if c["name"] == "library"][0]
        self.assertFalse(lib["ok"])
        self.assertIn("dataDir", lib["fix"])

    def test_probe_success_and_failure(self):
        with mock.patch.object(doctor, "resolve_data_dir", return_value=self.dir), \
             mock.patch.object(doctor, "PROBES", [("network: Fake", "http://fake")]), \
             mock.patch.object(gs, "fetch", return_value="{}"):
            report = doctor.run_doctor(probe=True)
        self.assertTrue(report["ok"])
        fake = [c for c in report["checks"] if c["name"] == "network: Fake"][0]
        self.assertTrue(fake["ok"])

        with mock.patch.object(doctor, "resolve_data_dir", return_value=self.dir), \
             mock.patch.object(doctor, "PROBES", [("network: Fake", "http://fake")]), \
             mock.patch.object(gs, "fetch", side_effect=TimeoutError("timed out")):
            report = doctor.run_doctor(probe=True, timeout=1)
        self.assertFalse(report["ok"])
        fake = [c for c in report["checks"] if c["name"] == "network: Fake"][0]
        self.assertFalse(fake["ok"])
        self.assertIn("WebSearch", fake["fix"])


if __name__ == "__main__":
    unittest.main()
