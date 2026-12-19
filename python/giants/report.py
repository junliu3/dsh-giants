# -*- coding: utf-8 -*-
"""Report library: save / list / read prior-art reports under the data dir."""
import datetime as dt
import json
import os
import re
from pathlib import Path

REPORT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,64}$")


def resolve_data_dir(data_dir=None):
    if data_dir:
        return Path(data_dir)
    env = os.environ.get("GIANTS_DATA_DIR")
    if env:
        return Path(env)
    # Agent-neutral default for the MCP server / CLI. The DSH plugin always
    # passes GIANTS_DATA_DIR (its own ~/.dsh/data/giants), so it is unaffected.
    return Path(os.path.expanduser("~")) / ".shoulders-of-giants"


def slugify(text, max_len=32):
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    slug = "-".join(words)
    slug = slug[:max_len].rstrip("-")
    return slug or "idea"


def save_report(idea, markdown, slug=None, data_dir=None, sources=None):
    """Write reports/<id>/report.md + meta.json; returns the meta dict."""
    idea = (idea or "").strip()
    markdown = (markdown or "").strip()
    if not idea:
        raise ValueError("idea is required")
    if len(markdown) < 80:
        raise ValueError("report markdown is too short (need at least 80 characters)")
    root = resolve_data_dir(data_dir)
    reports = root / "reports"
    reports.mkdir(parents=True, exist_ok=True)

    base = dt.date.today().strftime("%Y%m%d") + "-" + slugify(slug or idea)
    rid, n = base, 2
    while (reports / rid).exists():
        rid = f"{base}-{n}"
        n += 1

    folder = reports / rid
    folder.mkdir(parents=True)
    body = markdown if markdown.endswith("\n") else markdown + "\n"
    (folder / "report.md").write_text(body, encoding="utf-8")
    meta = {
        "id": rid,
        "idea": idea,
        "slug": slugify(slug or idea),
        "created_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "chars": len(markdown),
        "path": str(folder / "report.md"),
        "sources": list(sources or []),
    }
    (folder / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def list_reports(keyword="", limit=20, data_dir=None):
    root = resolve_data_dir(data_dir) / "reports"
    if not root.is_dir():
        return []
    kw = (keyword or "").strip().lower()
    items = []
    for entry in root.iterdir():
        if not entry.is_dir() or not REPORT_ID_RE.match(entry.name):
            continue
        meta_path = entry / "meta.json"
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - unreadable entry is skipped, not fatal
            continue
        meta.setdefault("id", entry.name)
        if kw and kw not in str(meta.get("idea", "")).lower() and kw not in entry.name.lower():
            continue
        items.append(meta)
    items.sort(key=lambda m: str(m.get("created_at", "")), reverse=True)
    return items[: max(1, int(limit or 20))]


def read_report(report_id, data_dir=None):
    rid = (report_id or "").strip()
    if not REPORT_ID_RE.match(rid):
        raise ValueError("invalid report id")
    folder = resolve_data_dir(data_dir) / "reports" / rid
    body_path = folder / "report.md"
    if not body_path.is_file():
        raise FileNotFoundError(str(body_path))
    meta = {}
    meta_path = folder / "meta.json"
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            meta = {}
    return meta, body_path.read_text(encoding="utf-8"), str(body_path)
