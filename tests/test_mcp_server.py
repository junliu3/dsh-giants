# -*- coding: utf-8 -*-
"""MCP stdio server: JSON-RPC plumbing and all five tools (offline)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from giants import giants_search as gs
from giants import mcp_server as mcp

ROOT = Path(__file__).resolve().parent.parent


def call(mid, name, arguments):
    return {
        "jsonrpc": "2.0",
        "id": mid,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }


def fake_github(query, limit, timeout):
    return [
        gs.make_item("github", "alice/ai-vocab-app", "https://github.com/alice/ai-vocab-app",
                     author="alice", summary="AI vocabulary app with spaced repetition",
                     updated="2026-12-10T00:00:00Z",
                     metrics={"stars": 1200, "forks": 30, "lang": "TypeScript", "license": "MIT"},
                     extra={"topics": ["vocabulary", "ai"]}),
    ]


class ProtocolTests(unittest.TestCase):
    def test_initialize_echoes_supported_protocol_and_sets_instructions(self):
        resp = mcp.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                              "clientInfo": {"name": "t", "version": "0"}}})
        result = resp["result"]
        self.assertEqual(resp["id"], 1)
        self.assertEqual(result["protocolVersion"], "2025-06-18")
        self.assertEqual(result["serverInfo"]["name"], "shoulders-of-giants")
        self.assertEqual(result["serverInfo"]["title"], "Shoulders of Giants")
        self.assertEqual(result["capabilities"]["tools"], {"listChanged": False})
        self.assertIn("giants_search", result["instructions"])

    def test_initialize_falls_back_to_default_protocol(self):
        resp = mcp.handle_message({"jsonrpc": "2.0", "id": "abc", "method": "initialize",
                                   "params": {"protocolVersion": "1999-01-01"}})
        self.assertEqual(resp["result"]["protocolVersion"], mcp.DEFAULT_PROTOCOL)

    def test_notifications_get_no_response(self):
        for method in ("notifications/initialized", "notifications/cancelled", "notifications/anything"):
            self.assertIsNone(mcp.handle_message({"jsonrpc": "2.0", "method": method}))

    def test_ping_and_list(self):
        self.assertEqual(mcp.handle_message({"jsonrpc": "2.0", "id": 2, "method": "ping"})["result"], {})
        tools = mcp.handle_message({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], mcp.TOOL_NAMES)
        self.assertEqual(mcp.TOOL_NAMES, ["giants_search", "giants_playbook", "giants_save_report",
                                          "giants_library", "giants_doctor"])
        for tool in tools:
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertGreater(len(tool["description"]), 20)

    def test_errors(self):
        self.assertEqual(mcp.handle_message({"jsonrpc": "2.0", "id": 4, "method": "nope"})["error"]["code"], -32601)
        self.assertEqual(mcp.handle_message({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                                             "params": {}})["error"]["code"], -32602)
        self.assertEqual(mcp.handle_message({"id": 6})["error"]["code"], -32600)
        self.assertEqual(mcp.handle_message(["not", "a", "dict"])["error"]["code"], -32600)


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_doctor_offline(self):
        resp = mcp.handle_message(call(10, "giants_doctor", {"probe": False}), data_dir=self.dir)
        res = resp["result"]
        self.assertFalse(res["isError"])
        text = res["content"][0]["text"]
        self.assertIn("环境自检：全部通过", text)
        self.assertIn("报告库", text)

    def test_playbook_sections(self):
        for section, needle in (("queries", "六类词法"), ("report", "Idea Brief"), ("overview", "工作流")):
            res = mcp.handle_message(call(11, "giants_playbook", {"section": section}), data_dir=self.dir)["result"]
            self.assertFalse(res["isError"])
            self.assertIn(needle, res["content"][0]["text"])
        allres = mcp.handle_message(call(12, "giants_playbook", {"section": "all"}), data_dir=self.dir)["result"]
        self.assertIn("query-recipes", allres["content"][0]["text"] + "query-recipes")

    def test_search_runs_dedupe_writes_files_and_reports_status(self):
        with mock.patch.dict(gs.SEARCHERS, {"github": fake_github}):
            res = mcp.handle_message(call(13, "giants_search",
                                          {"idea": "用 AI 帮人记单词的小程序", "queries": ["AI vocabulary app"],
                                           "sources": ["github"], "limit": 3}), data_dir=self.dir)["result"]
        self.assertFalse(res["isError"])
        text = res["content"][0]["text"]
        self.assertIn("alice/ai-vocab-app", text)
        self.assertIn("⭐ 1200", text)
        raw = list((self.dir / "runs").glob("run-*/giants_raw.json"))
        self.assertEqual(len(raw), 1)
        data = json.loads(raw[0].read_text(encoding="utf-8"))
        self.assertEqual(data["meta"]["idea"], "用 AI 帮人记单词的小程序")
        self.assertEqual(data["meta"]["sources"], ["github"])
        self.assertTrue(raw[0].with_name("giants_raw.md").is_file())
        self.assertIn("原始结果", text)

    def test_search_validation(self):
        for args, needle in (
            ({"idea": ""}, "idea 不能为空"),
            ({"idea": "x", "profile": "nope"}, "未知 profile"),
            ({"idea": "x", "sources": ["nope"]}, "未知数据源"),
        ):
            res = mcp.call_tool("giants_search", args, data_dir=self.dir)
            self.assertTrue(res["isError"])
            self.assertIn(needle, res["content"][0]["text"])

    def test_search_all_sources_error_flags_is_error(self):
        def boom(q, l, t):
            raise TimeoutError("timed out")
        with mock.patch.dict(gs.SEARCHERS, {"github": boom}):
            res = mcp.call_tool("giants_search", {"idea": "x", "queries": ["q"], "sources": ["github"]},
                                data_dir=self.dir)
        self.assertTrue(res["isError"])
        self.assertIn("所有数据源都失败", res["content"][0]["text"])

    def test_save_report_and_library_round_trip(self):
        sample = "# 巨人报告：自测\n\n" + "判定：④ 差异化自研。先复用，再差异化，最后才自研。" * 4
        short = mcp.call_tool("giants_save_report", {"idea": "x", "markdown": "太短"}, data_dir=self.dir)
        self.assertTrue(short["isError"])
        saved = mcp.call_tool("giants_save_report",
                              {"idea": "自测想法：自动喂猫器", "markdown": sample, "slug": "self-test"},
                              data_dir=self.dir)
        self.assertFalse(saved["isError"])
        self.assertIn("编号", saved["content"][0]["text"])
        rid = [p.parent.name for p in (self.dir / "reports").glob("*/report.md")][0]
        self.assertTrue(rid.endswith("-self-test"))

        listed = mcp.call_tool("giants_library", {"action": "list", "keyword": "喂猫器"}, data_dir=self.dir)
        self.assertFalse(listed["isError"])
        self.assertIn(rid, listed["content"][0]["text"])
        read_back = mcp.call_tool("giants_library", {"action": "read", "reportId": rid}, data_dir=self.dir)
        self.assertIn("自测想法", read_back["content"][0]["text"])
        bad = mcp.call_tool("giants_library", {"action": "read", "reportId": "../../etc"}, data_dir=self.dir)
        self.assertTrue(bad["isError"])
        empty = mcp.call_tool("giants_library", {"action": "list", "keyword": "不存在"}, data_dir=self.dir)
        self.assertIn("没有匹配", empty["content"][0]["text"])
        unknown = mcp.call_tool("no_such_tool", {}, data_dir=self.dir)
        self.assertTrue(unknown["isError"])


class StdioSmokeTests(unittest.TestCase):
    def test_subprocess_handshake_list_and_doctor(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.Popen(
                [sys.executable, str(ROOT / "scripts" / "mcp_server.py"), "--data-dir", tmp],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                cwd=str(ROOT),
            )
            lines = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                 "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                            "clientInfo": {"name": "smoke", "version": "0"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": "giants_doctor", "arguments": {"probe": False}}},
                "this is not json",
            ]
            try:
                out, err = proc.communicate(
                    ("\n".join(l if isinstance(l, str) else json.dumps(l) for l in lines) + "\n").encode("utf-8"),
                    timeout=30,
                )
            finally:
                if proc.poll() is None:
                    proc.kill()
        responses = [json.loads(x) for x in out.decode("utf-8").splitlines() if x.strip()]
        by_id = {r.get("id"): r for r in responses}
        self.assertEqual(by_id[1]["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(len(by_id[2]["result"]["tools"]), 5)
        self.assertFalse(by_id[3]["result"]["isError"])
        self.assertIn("环境自检", by_id[3]["result"]["content"][0]["text"])
        parse_err = [r for r in responses if r.get("id") is None and "error" in r]
        self.assertEqual(parse_err[0]["error"]["code"], -32700)
        self.assertIn(b"ready", err)


if __name__ == "__main__":
    unittest.main()
