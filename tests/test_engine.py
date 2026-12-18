# -*- coding: utf-8 -*-
"""Orchestration: caps, dedupe, sorting, failure isolation, Markdown digest."""
import unittest
from unittest import mock

from giants import giants_search as gs


def gh_item(title, url, stars):
    return gs.make_item("github", title, url, metrics={"stars": stars, "forks": 1},
                        extra={"topics": []})


class RunTests(unittest.TestCase):
    def test_failures_are_isolated_and_status_distinguishes_partial_from_error(self):
        calls = []

        def fake_hn(query, limit, timeout):
            calls.append(query)
            if query == "ok":
                return [gs.make_item("hn", "story", "https://example.com/1", metrics={"points": 5})]
            raise TimeoutError("The read operation timed out")

        def fake_github(query, limit, timeout):
            raise RuntimeError("GitHub 限流或拒绝访问 (HTTP 403)")

        with mock.patch.dict(gs.SEARCHERS, {"hn": fake_hn, "github": fake_github}):
            items, status = gs.run(["ok", "bad"], ["hn", "github"], 5, timeout=2, workers=4)

        self.assertEqual([it["title"] for it in items["hn"]], ["story"])
        self.assertEqual(status["hn"]["status"], "partial")
        self.assertIn("timed out", status["hn"]["note"])
        self.assertEqual(status["github"]["status"], "error")
        self.assertIn("403", status["github"]["note"])
        self.assertEqual(items["github"], [])


class BuildResultTests(unittest.TestCase):
    def test_dedupe_sort_limit_and_meta(self):
        def fake_github(query, limit, timeout):
            return [
                gh_item("b/repo", "https://github.com/b/repo", 10),
                gh_item("a/repo", "https://github.com/a/repo", 500),
                gh_item("a/repo-dup", "https://github.com/a/repo/", 1),  # same URL modulo trailing slash
                gh_item("c/repo", "https://github.com/c/repo", 50),
            ]

        with mock.patch.dict(gs.SEARCHERS, {"github": fake_github}):
            result = gs.build_result(idea="一个点子", queries=["q1"], profile="software",
                                     sources=["github"], limit=2, timeout=2, workers=2)

        self.assertEqual(list(result.keys()), ["meta", "items"])
        meta = result["meta"]
        self.assertEqual(meta["idea"], "一个点子")
        self.assertEqual(meta["sources"], ["github"])
        self.assertEqual(meta["queries"], ["q1"])
        self.assertEqual(meta["source_status"]["github"]["count"], 2)
        self.assertEqual([it["title"] for it in result["items"]], ["a/repo", "c/repo"])
        self.assertIsInstance(meta["elapsed_s"], (int, float))

    def test_query_cap_notes_truncation(self):
        calls = []

        def fake_github(query, limit, timeout):
            calls.append(query)
            return []

        with mock.patch.dict(gs.SEARCHERS, {"github": fake_github}):
            result = gs.build_result(idea="x", queries=["q1", "q2", "q3", "q4", "q5"],
                                     sources=["github"], limit=2, timeout=2, workers=2)

        self.assertEqual(calls, ["q1", "q2", "q3", "q4"])  # GitHub cap = 4 per run
        self.assertIn("4/5", result["meta"]["source_status"]["github"]["note"])

    def test_unknown_query_list_raises(self):
        with self.assertRaises(ValueError):
            gs.build_result(idea="x", queries=[], sources=["github"])


class MarkdownTests(unittest.TestCase):
    def test_digest_contains_status_table_items_and_error_rows(self):
        result = {
            "meta": {
                "idea": "一个点子", "profile": "software", "queries": ["q1", "q2"],
                "sources": ["github", "hn", "v2ex"],
                "limit": 5, "generated_at": "2026-12-18 20:00:00", "elapsed_s": 1.2,
                "source_status": {
                    "github": {"status": "ok", "count": 1, "note": ""},
                    "hn": {"status": "error", "count": 0, "note": "timeout"},
                    "v2ex": {"status": "partial", "count": 1, "note": "one query failed"},
                },
            },
            "items": [
                gs.make_item("github", "a/repo", "https://github.com/a/repo",
                             author="alice", summary="does things", updated="2026-12-01T00:00:00Z",
                             metrics={"stars": 5, "forks": 2, "lang": "Python", "license": "MIT"}),
                gs.make_item("v2ex", "求推荐", "https://www.v2ex.com/t/1",
                             metrics={"replies": 3}),
            ],
        }
        md = gs.to_markdown(result)
        self.assertIn("| GitHub | ok | 1 |  |", md)
        self.assertIn("| Hacker News | error | 0 | timeout |", md)
        self.assertIn("| V2EX | partial | 1 | one query failed |", md)
        self.assertIn("**a/repo** — ⭐ 5 · fork 2 · 语言 Python · 许可 MIT — https://github.com/a/repo", md)
        self.assertIn("by alice · 更新 2026-12-01 · does things", md)
        self.assertIn("_无结果（error: timeout）_", md)
        self.assertIn("合计 2 条去重结果", md)
        self.assertIn("**求推荐** — 回复 3 — https://www.v2ex.com/t/1", md)


if __name__ == "__main__":
    unittest.main()
