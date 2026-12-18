# -*- coding: utf-8 -*-
"""Source parsers tested offline against fixture payloads (fetch is patched)."""
import json
import unittest
from unittest import mock

from giants import giants_search as gs

BILI_HTML = """
<div class="bili-video-card">
  <div class="bili-video-card__stats">
    <span class="bili-video-card__stats--item"><span>2.1万</span></span>
    <span class="bili-video-card__stats--item"><span>16:32</span></span>
  </div>
  <a href="//www.bilibili.com/video/BV1P6exzDES2/">
    <h3 class="bili-video-card__info--tit" title="白嫖Notion的正确方式">白嫖<em>Notion</em>的正确方式</h3>
  </a>
  <div class="bili-video-card__info--bottom">
    <a class="bili-video-card__info--owner"><span class="bili-video-card__info--author">seven科技生活</span>
    <span class="bili-video-card__info--date"> · 2025年8月25日</span></a>
  </div>
</div>
<div class="bili-video-card">
  <div class="bili-video-card__stats">
    <span class="bili-video-card__stats--item"><span>345</span></span>
  </div>
  <a href="//www.bilibili.com/video/BV1xx411c7mD/">
    <h3 class="bili-video-card__info--tit" title="第二条测试视频">第二条测试视频</h3>
  </a>
  <span class="bili-video-card__info--author">测试UP</span>
  <span class="bili-video-card__info--date"> · 2024年1月2日</span>
</div>
"""


def fake_fetch(payloads):
    def _fetch(url, timeout=20, headers=None):
        for key, value in payloads.items():
            if key in url:
                return value if isinstance(value, str) else json.dumps(value)
        raise AssertionError("unexpected url: " + url)
    return _fetch


class GithubTests(unittest.TestCase):
    def test_filters_unrelated_repo_and_maps_fields(self):
        payload = {
            "items": [
                {"full_name": "noise/bundler", "html_url": "https://github.com/noise/bundler",
                 "description": "Fast bundler in Rust", "stargazers_count": 99999, "forks_count": 10,
                 "language": "Rust", "license": {"spdx_id": "MIT"}, "pushed_at": "2026-12-01T00:00:00Z",
                 "created_at": "2024-01-01T00:00:00Z", "topics": [], "owner": {"login": "noise"}},
                {"full_name": "someone/ai-vocab-app", "html_url": "https://github.com/someone/ai-vocab-app",
                 "description": "AI vocabulary app with spaced repetition", "stargazers_count": 1200,
                 "forks_count": 30, "language": "TypeScript", "license": {"spdx_id": "MIT"},
                 "pushed_at": "2026-12-10T00:00:00Z", "created_at": "2025-02-02T00:00:00Z",
                 "topics": ["vocabulary", "ai"], "owner": {"login": "someone"}},
            ]
        }
        with mock.patch.object(gs, "fetch", fake_fetch({"api.github.com/search/repositories": payload})):
            rows = gs.search_github("AI vocabulary app", 5, 10)
        self.assertEqual([r["title"] for r in rows], ["someone/ai-vocab-app"])
        self.assertEqual(rows[0]["metrics"]["stars"], 1200)
        self.assertEqual(rows[0]["metrics"]["license"], "MIT")
        self.assertEqual(rows[0]["updated"], "2026-12-10")

    def test_falls_back_to_originals_when_nothing_matches(self):
        payload = {"items": [{"full_name": "a/b", "html_url": "https://github.com/a/b", "description": "zzz",
                              "stargazers_count": 1, "forks_count": 0, "pushed_at": "2026-01-01T00:00:00Z"}]}
        with mock.patch.object(gs, "fetch", fake_fetch({"api.github.com": payload})):
            rows = gs.search_github("quantum basket weaving", 5, 10)
        self.assertEqual(len(rows), 1)

    def test_rate_limit_error_mentions_token(self):
        err = gs.urllib.error.HTTPError("https://api.github.com", 403, "rate limited", {}, None)
        with mock.patch.object(gs, "fetch", side_effect=err):
            with self.assertRaises(RuntimeError) as ctx:
                gs.search_github("x", 1, 5)
        self.assertIn("GITHUB_TOKEN", str(ctx.exception))


class OtherSourcesTests(unittest.TestCase):
    def test_hn(self):
        payload = {"hits": [
            {"objectID": "123", "title": "Show HN: Anki alternative", "url": "https://example.com/a",
             "author": "bob", "points": 305, "num_comments": 135, "created_at": "2026-11-26T10:00:00Z"},
            {"objectID": "124", "title": "", "story_title": "", "url": "x"},
        ]}
        with mock.patch.object(gs, "fetch", fake_fetch({"hn.algolia.com": payload})):
            rows = gs.search_hn("anki alternative", 5, 10)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["metrics"], {"points": 305, "comments": 135})
        self.assertEqual(rows[0]["created"], "2026-11-26")

    def test_reddit_builds_permalink_and_date(self):
        payload = {"data": [{
            "title": "I built a free Anki alternative", "permalink": "/r/SideProject/comments/abc/x/",
            "author": "alice", "score": 77, "num_comments": 12, "subreddit": "SideProject",
            "created_utc": 1700000000, "selftext": "hello",
        }]}
        with mock.patch.object(gs, "fetch", fake_fetch({"api.pullpush.io": payload})):
            rows = gs.search_reddit("anki alternative", 5, 10)
        self.assertEqual(rows[0]["url"], "https://www.reddit.com/r/SideProject/comments/abc/x/")
        self.assertEqual(rows[0]["created"], "2023-11-14")
        self.assertEqual(rows[0]["metrics"]["subreddit"], "SideProject")

    def test_bilibili_parses_cards(self):
        with mock.patch.object(gs, "fetch", fake_fetch({"search.bilibili.com": BILI_HTML})):
            rows = gs.search_bilibili("notion", 5, 10)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "白嫖Notion的正确方式")
        self.assertEqual(rows[0]["url"], "https://www.bilibili.com/video/BV1P6exzDES2/")
        self.assertEqual(rows[0]["author"], "seven科技生活")
        self.assertEqual(rows[0]["metrics"]["plays"], 21000)
        self.assertEqual(rows[0]["metrics"]["plays_text"], "2.1万")
        self.assertIn("2025年8月25日", rows[0]["created"])
        self.assertEqual(rows[1]["metrics"]["plays"], 345)

    def test_huggingface(self):
        payload = [{"id": "someone/tts-zh", "downloads": 2011, "likes": 19,
                    "lastModified": "2026-12-01T00:00:00Z", "pipeline_tag": "text-to-speech"}]
        with mock.patch.object(gs, "fetch", fake_fetch({"huggingface.co/api/models": payload})):
            rows = gs.search_huggingface("tts zh", 5, 10)
        self.assertEqual(rows[0]["title"], "someone/tts-zh")
        self.assertEqual(rows[0]["metrics"], {"downloads": 2011, "likes": 19})

    def test_npm_keeps_relevance_and_filters_noise(self):
        payload = {"objects": [
            {"package": {"name": "unrelated-popular", "description": "bundler", "keywords": ["build"],
                         "links": {"npm": "https://www.npmjs.com/package/unrelated-popular"},
                         "publisher": {"username": "x"}, "date": "2026-01-01T00:00:00Z", "version": "1.0.0"},
             "downloads": {"monthly": 99999999}, "score": {"final": 0.99}},
            {"package": {"name": "amber-cards", "description": "A spaced repetition app that turns conversations into flashcards",
                         "keywords": ["spaced-repetition", "flashcards"],
                         "links": {"repository": "https://github.com/x/amber-cards"},
                         "publisher": {"username": "julian"}, "date": "2026-03-07T00:00:00Z", "version": "0.8.0"},
             "downloads": {"monthly": 60}, "score": {"final": 0.42}},
        ]}
        with mock.patch.object(gs, "fetch", fake_fetch({"registry.npmjs.org": payload})):
            rows = gs.search_npm("spaced repetition app", 5, 10)
        self.assertEqual([r["title"] for r in rows], ["amber-cards"])
        self.assertEqual(rows[0]["metrics"]["monthly_downloads"], 60)
        self.assertEqual(rows[0]["extra"]["relevance"], 0.42)
        # npm is sorted by registry relevance, not downloads
        self.assertGreater(
            gs.sort_key("npm", rows[0]),
            gs.sort_key("npm", gs.make_item("npm", "x", "u", metrics={"monthly_downloads": 10**9}, extra={"relevance": 0.1})),
        )

    def test_hackaday(self):
        payload = [{"id": 1, "title": "Snooping LED States", "url": "https://hackaday.com/2026/12/08/x/", "subtype": "post"}]
        with mock.patch.object(gs, "fetch", fake_fetch({"hackaday.com/wp-json": payload})):
            rows = gs.search_hackaday("robot", 5, 10)
        self.assertEqual(rows[0]["title"], "Snooping LED States")

    def test_v2ex(self):
        payload = {"hits": [{"_id": "627118", "_source": {"id": 627118, "title": "Notion 中文社区分享",
                                                          "member": "linmi", "replies": 41,
                                                          "created": "2019-12-09T00:20:34"},
                             "highlight": {"content": ["上周 <em>Notion</em> 中文社区发起了活动"]}}]}
        with mock.patch.object(gs, "fetch", fake_fetch({"sov2ex.com": payload})):
            rows = gs.search_v2ex("notion", 5, 10)
        self.assertEqual(rows[0]["url"], "https://www.v2ex.com/t/627118")
        self.assertEqual(rows[0]["metrics"], {"replies": 41})
        self.assertIn("Notion", rows[0]["summary"])


class HelperTests(unittest.TestCase):
    def test_cn_count(self):
        self.assertEqual(gs.cn_count("2.1万"), 21000)
        self.assertEqual(gs.cn_count("1.2亿"), 120000000)
        self.assertEqual(gs.cn_count("345"), 345)
        self.assertEqual(gs.cn_count(""), 0)

    def test_query_tokens(self):
        toks = gs.query_tokens("AI 背单词 app")
        self.assertIn("背单", toks)
        self.assertIn("单词", toks)
        self.assertNotIn("app", toks)  # stopword
        self.assertNotIn("ai", toks)   # too short


if __name__ == "__main__":
    unittest.main()
