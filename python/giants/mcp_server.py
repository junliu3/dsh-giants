# -*- coding: utf-8 -*-
"""Shoulders of Giants — MCP server over stdio.

Newline-delimited JSON-RPC 2.0 (MCP stdio transport), stdlib only.
Works with Claude Code, Codex CLI and any other MCP client:

    python scripts/mcp_server.py            # from a repo checkout
    python <skill>/scripts/mcp_server.py    # from an installed skill folder

stdout carries protocol messages only; logs go to stderr.
"""
import argparse
import datetime as dt
import json
import os
import sys
import traceback
from pathlib import Path

from . import __version__
from .doctor import run_doctor
from .giants_search import ALL_SOURCES, DEFAULT_TIMEOUT, PROFILES, build_result, to_markdown
from .queries import auto_queries, detect_profile
from .report import REPORT_ID_RE, list_reports, read_report, resolve_data_dir, save_report

SERVER_NAME = "shoulders-of-giants"
SERVER_TITLE = "Shoulders of Giants"
SUPPORTED_PROTOCOLS = ("2024-11-05", "2025-03-26", "2025-06-18")
DEFAULT_PROTOCOL = "2025-06-18"
RESULT_CHAR_CAP = 14000
DOC_CHAR_CAP = 18000

INSTRUCTIONS = (
    "站在巨人的肩膀上 / Shoulders of Giants — prior-art search before building anything. "
    "When the user says they want to build/make something (product, app, mini program, website, plugin, AI tool, "
    "hardware, DIY project, 3D print, content account, physical product, side hustle) or asks whether someone already "
    "built it / who the competitors are / whether it is worth doing: "
    "(1) call giants_playbook with section 'queries' (and 'platforms' when needed) and craft 4-8 bilingual queries, best first; "
    "(2) call giants_search with the idea and queries; "
    "(3) cover platforms without a public API (Product Hunt, 抖音, 小红书, 公众号, X, LinkedIn, Facebook, Threads, Discord, "
    "Medium, Substack, DIY / 3D-printing communities) with your own web search using the playbook's site: recipes; "
    "(4) verify the top 3-6 hits, then write a 巨人报告 following giants_playbook(report) and save it with giants_save_report; "
    "(5) end with exactly one verdict: ① 直接用 ② 套壳小改 ③ 组合积木 ④ 差异化自研 ⑤ 劝退/换角度. "
    "Never invent projects, stars or prices; mark unopened results 未核实; 'not found' is not proof that nobody built it."
)

PLAYBOOK = {
    "overview": ["SKILL.md"],
    "queries": ["references/query-recipes.md"],
    "platforms": ["references/platform-playbook.md"],
    "report": ["references/report-template.md"],
    "all": [
        "SKILL.md",
        "references/query-recipes.md",
        "references/platform-playbook.md",
        "references/report-template.md",
    ],
}

TOOLS = [
    {
        "name": "giants_search",
        "description": (
            "先例检索主工具（Shoulders of Giants）：给定「我想做一个 X」的想法，并行搜索 GitHub、Hacker News、Reddit、"
            "Bilibili、Hugging Face、npm、Hackaday、V2EX 八个公开数据源，返回带热度/活跃时间/许可的 Markdown 摘要，"
            "并把原始 JSON/MD 存进报告库。建议先用 giants_playbook(section=queries) 取查询词配方，把 4–8 个中英查询词"
            "按重要性放进 queries；不传 queries 时按 idea 自动扩词（较弱）。单源失败只体现在 source_status 状态表里，不中断整体。"
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "idea": {"type": "string", "description": "一句话想法，如「帮人用 AI 记单词的小程序」"},
                "queries": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "搜索词（建议 4–8 个，中英都要，靠前的优先；GitHub 只用前 4 个）",
                },
                "profile": {
                    "type": "string",
                    "enum": ["software", "ai", "hardware", "content", "business", "all"],
                    "description": "数据源组合：software（默认）/ ai / hardware / content / business / all",
                },
                "sources": {
                    "type": "array",
                    "items": {"type": "string", "enum": ALL_SOURCES},
                    "description": "可选，手动指定数据源（优先于 profile）",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 15, "default": 8,
                          "description": "每个数据源最多保留多少条"},
                "timeoutSec": {"type": "integer", "minimum": 5, "maximum": 45, "default": 20,
                               "description": "单次请求超时秒数"},
            },
            "required": ["idea"],
        },
    },
    {
        "name": "giants_playbook",
        "description": (
            "读取「站在巨人的肩膀上」方法论手册：overview=6 步工作流与五档判定；queries=六类扩词配方与平台黑话；"
            "platforms=各平台检索入口、site: 语法、按点子类型选战场；report=报告模板；all=全部。"
            "用户说「我想做一个 X，先看看有没有人做过」时先取 queries（及 platforms），再调 giants_search。"
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "section": {
                    "type": "string",
                    "enum": ["overview", "queries", "platforms", "report", "all"],
                    "default": "overview",
                    "description": "要读取的章节，默认 overview",
                },
            },
        },
    },
    {
        "name": "giants_save_report",
        "description": (
            "把一份「巨人报告」Markdown 存进报告库（reports/<日期>-<slug>/report.md + meta.json），返回编号与路径。"
            "先按 giants_playbook(section=report) 的模板写好完整报告正文，再调用本工具；保存后可用 giants_library 读回。"
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "idea": {"type": "string", "description": "报告对应的想法（一句话）"},
                "markdown": {"type": "string", "description": "完整报告正文（Markdown，至少 80 字，建议按模板 0–8 节）"},
                "slug": {"type": "string", "description": "可选，英文短名（小写字母、数字、短横线），用来生成报告编号"},
            },
            "required": ["idea", "markdown"],
        },
    },
    {
        "name": "giants_library",
        "description": (
            "浏览已保存的巨人报告库。action=list 列出报告（可按关键词筛选）；action=read 读回某份报告正文（参数 reportId）。"
            "用户问「之前查过哪些点子 / 把上次那份报告发我看看」时使用。"
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {"type": "string", "enum": ["list", "read"], "default": "list"},
                "keyword": {"type": "string", "description": "list 时的想法/编号关键词"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
                "reportId": {"type": "string", "description": "read 时的报告编号（如 20261218-ai-video-clipper）"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "giants_doctor",
        "description": (
            "检查「站在巨人的肩膀上」运行环境：Python、检索引擎、报告库写权限、GitHub token（可选），"
            "并默认联网探测 GitHub / Hacker News / Bilibili 是否可达。用户问「这个工具能不能用 / 怎么没结果 / 报错了」时先调用。"
        ),
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "probe": {"type": "boolean", "default": True, "description": "是否联网探测数据源可达性（默认 true）"},
            },
        },
    },
]
TOOL_NAMES = [t["name"] for t in TOOLS]


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def skill_dir():
    """Locate the folder holding SKILL.md + references/ (repo layout or installed skill layout)."""
    env = os.environ.get("GIANTS_SKILL_DIR")
    if env and (Path(env) / "SKILL.md").is_file():
        return Path(env)
    root = Path(__file__).resolve().parent.parent.parent  # repo root, or skill root in the bundled layout
    for cand in (root / "skill", root):
        if (cand / "SKILL.md").is_file():
            return cand
    return root / "skill"


def _clip(text, cap, note):
    body = str(text or "")
    if len(body) <= cap:
        return body
    return f"{body[:cap]}\n\n…（已截断，完整内容见 {note}）"


def _clamp(value, lo, hi, default):
    try:
        return max(lo, min(hi, int(value)))
    except (TypeError, ValueError):
        return default


def _new_run_id():
    return "run-" + dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + os.urandom(2).hex()


def text_result(text, is_error=False):
    return {"content": [{"type": "text", "text": str(text)}], "isError": bool(is_error)}


# --------------------------------------------------------------------------- #
# tool implementations
# --------------------------------------------------------------------------- #
def _tool_search(args, data_dir):
    idea = str(args.get("idea") or "").strip()
    if not idea:
        return text_result("idea 不能为空", True)

    raw_queries = args.get("queries")
    queries = []
    if isinstance(raw_queries, list):
        queries = [str(q).strip() for q in raw_queries if str(q).strip()]
    if not queries:
        queries = auto_queries(idea)
    if not queries:
        return text_result("无法从 idea 自动生成查询词，请显式传 queries", True)

    profile = str(args.get("profile") or detect_profile(idea))
    if profile not in PROFILES:
        return text_result(f"未知 profile：{profile}；可选：{', '.join(sorted(PROFILES))}", True)

    sources = args.get("sources")
    if sources:
        if not isinstance(sources, list):
            return text_result("sources 必须是数据源名称的数组", True)
        sources = [str(s).strip().lower() for s in sources if str(s).strip()]
        bad = [s for s in sources if s not in ALL_SOURCES]
        if bad:
            return text_result(f"未知数据源：{', '.join(bad)}；可选：{', '.join(ALL_SOURCES)}", True)
    else:
        sources = None

    limit = _clamp(args.get("limit"), 1, 15, 8)
    timeout = _clamp(args.get("timeoutSec"), 5, 45, DEFAULT_TIMEOUT)

    root = resolve_data_dir(data_dir)
    run_id = _new_run_id()
    run_dir = root / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    raw_json = run_dir / "giants_raw.json"
    raw_md = run_dir / "giants_raw.md"

    result = build_result(idea=idea, queries=queries, profile=profile, sources=sources,
                          limit=limit, timeout=timeout)
    md = to_markdown(result)
    raw_json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    raw_md.write_text(md, encoding="utf-8")

    status = result["meta"]["source_status"]
    any_ok = any(v["status"] != "error" for v in status.values())
    text = md
    if not any_ok:
        text = "⚠ 本轮所有数据源都失败了，不要据此判断「没人做过」。\n" + text
    text += f"\n---\n原始结果：{raw_json}\n（运行编号 {run_id}）"
    return text_result(_clip(text, RESULT_CHAR_CAP, str(raw_md)), not any_ok)


def _tool_playbook(args, data_dir):
    section = str(args.get("section") or "overview")
    if section not in PLAYBOOK:
        section = "overview"
    base = skill_dir()
    parts, missing = [], []
    for rel in PLAYBOOK[section]:
        path = base / rel
        if path.is_file():
            parts.append(path.read_text(encoding="utf-8").strip())
        else:
            missing.append(str(path))
    if not parts:
        return text_result("找不到手册文件：" + ", ".join(missing) + "（请确认安装目录里包含 SKILL.md 和 references/）", True)
    joined = "\n\n---\n\n".join(parts)
    return text_result(_clip(joined, DOC_CHAR_CAP, str(base / PLAYBOOK[section][0])), False)


def _tool_save_report(args, data_dir):
    idea = str(args.get("idea") or "").strip()
    markdown = str(args.get("markdown") or "")
    if not idea:
        return text_result("idea 不能为空", True)
    if len(markdown.strip()) < 80:
        return text_result("报告内容太短（至少 80 字）。请按 giants_playbook(section=report) 的模板补全后再保存。", True)
    slug = str(args.get("slug") or "").strip() or None
    try:
        meta = save_report(idea, markdown, slug=slug, data_dir=resolve_data_dir(data_dir))
    except ValueError as e:
        return text_result(f"保存失败：{e}", True)
    lines = [
        "报告已保存",
        f"编号 {meta['id']}",
        f"文件 {meta['path']}",
        f"{meta['chars']} 字｜{meta['created_at']}",
    ]
    return text_result("\n".join(lines), False)


def _tool_library(args, data_dir):
    action = str(args.get("action") or "list")
    root = resolve_data_dir(data_dir)
    if action == "read":
        rid = str(args.get("reportId") or "").strip()
        if not REPORT_ID_RE.match(rid):
            return text_result("reportId 不合法（只允许小写字母、数字和短横线）", True)
        try:
            meta, body, path = read_report(rid, data_dir=root)
        except (ValueError, FileNotFoundError):
            return text_result(f"找不到报告 {rid}（报告库 {root / 'reports'}）", True)
        head = f"报告 {rid}｜{meta.get('idea', '')}｜{meta.get('created_at', '')}"
        return text_result(f"{head}\n\n{_clip(body, RESULT_CHAR_CAP, path)}", False)

    keyword = str(args.get("keyword") or "").strip().lower()
    limit = _clamp(args.get("limit"), 1, 100, 20)
    items = list_reports(keyword=keyword, limit=limit, data_dir=root)
    if not items:
        return text_result(f"没有匹配的报告（报告库 {root / 'reports'}）", False)
    total = len(list_reports(keyword=keyword, limit=100000, data_dir=root))
    lines = [f"报告库共 {total} 份，显示前 {len(items)} 份："]
    for m in items:
        lines.append(f"- {m.get('id', '')}｜{m.get('idea', '')}｜{m.get('chars', 0)} 字｜{m.get('created_at', '')}")
    return text_result("\n".join(lines), False)


def _tool_doctor(args, data_dir):
    probe = args.get("probe", True) is not False
    report = run_doctor(probe=probe, data_dir=data_dir)
    lines = [f"环境自检：{'全部通过' if report['ok'] else '存在未通过项'}（python {report['python']}）"]
    for c in report["checks"]:
        lines.append(f"  {'OK  ' if c['ok'] else 'FAIL'} {c['name']}  {c['detail']}")
        if not c["ok"] and c.get("fix"):
            lines.append(f"       -> {c['fix']}")
    lines.append(f"报告库 {report['paths']['dataDir']}")
    return text_result("\n".join(lines), not report["ok"])


def call_tool(name, arguments=None, data_dir=None):
    """Execute a tool and return an MCP CallToolResult dict."""
    args = arguments if isinstance(arguments, dict) else {}
    try:
        if name == "giants_search":
            return _tool_search(args, data_dir)
        if name == "giants_playbook":
            return _tool_playbook(args, data_dir)
        if name == "giants_save_report":
            return _tool_save_report(args, data_dir)
        if name == "giants_library":
            return _tool_library(args, data_dir)
        if name == "giants_doctor":
            return _tool_doctor(args, data_dir)
    except Exception as e:  # noqa: BLE001 - surface as a tool error, keep the server alive
        traceback.print_exc(file=sys.stderr)
        return text_result(f"工具执行失败：{type(e).__name__}: {e}", True)
    return text_result(f"未知工具：{name}。可用：{', '.join(TOOL_NAMES)}", True)


# --------------------------------------------------------------------------- #
# JSON-RPC 2.0 / MCP plumbing
# --------------------------------------------------------------------------- #
def _rpc_error(mid, code, message, data=None):
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": mid, "error": err}


def handle_message(msg, data_dir=None):
    """Handle one decoded JSON-RPC message. Returns the response dict, or None for notifications."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
        return _rpc_error(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")

    method = msg.get("method")
    mid = msg.get("id")
    is_notification = "id" not in msg
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

    if method == "initialize":
        requested = params.get("protocolVersion")
        proto = requested if requested in SUPPORTED_PROTOCOLS else DEFAULT_PROTOCOL
        result = {
            "protocolVersion": proto,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "title": SERVER_TITLE, "version": __version__},
            "instructions": INSTRUCTIONS,
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name = params.get("name")
        if not isinstance(name, str) or not name:
            if is_notification:
                return None
            return _rpc_error(mid, -32602, "Invalid params: tools/call needs a tool name")
        result = call_tool(name, params.get("arguments"), data_dir=data_dir)
    elif method in ("resources/list",):
        result = {"resources": []}
    elif method in ("prompts/list",):
        result = {"prompts": []}
    elif method in ("notifications/initialized", "notifications/cancelled", "notifications/progress"):
        return None
    elif not isinstance(method, str) or method.startswith("notifications/"):
        return None
    else:
        if is_notification:
            return None
        return _rpc_error(mid, -32601, f"Method not found: {method}")

    if is_notification:
        return None
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(stdin=None, stdout=None, data_dir=None):
    """Read newline-delimited JSON-RPC from stdin, write responses to stdout."""
    ins = stdin if stdin is not None else sys.stdin
    outs = stdout if stdout is not None else sys.stdout
    for line in ins:
        line = (line or "").strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as e:
            resp = _rpc_error(None, -32700, f"Parse error: {e}")
        else:
            try:
                resp = handle_message(msg, data_dir=data_dir)
            except Exception as e:  # noqa: BLE001 - never kill the stdio loop
                traceback.print_exc(file=sys.stderr)
                mid = msg.get("id") if isinstance(msg, dict) else None
                resp = _rpc_error(mid, -32603, f"Internal error: {e}")
        if resp is not None:
            outs.write(json.dumps(resp, ensure_ascii=False) + "\n")
            outs.flush()


def main(argv=None):
    ap = argparse.ArgumentParser(prog=f"{SERVER_NAME}-mcp", description="Shoulders of Giants MCP server (stdio)")
    ap.add_argument("--data-dir", default="", help="override the library root (default ~/.shoulders-of-giants)")
    ap.add_argument("--version", action="version", version=f"{SERVER_NAME} {__version__}")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)

    for stream in (sys.stdin, sys.stdout):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001 - non-reconfigurable streams (tests) are fine
            pass
    root = resolve_data_dir(args.data_dir or None)
    sys.stderr.write(f"[{SERVER_NAME}] MCP server v{__version__} ready (library {root})\n")
    sys.stderr.flush()
    try:
        serve(data_dir=args.data_dir or None)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
