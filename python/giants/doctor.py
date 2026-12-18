# -*- coding: utf-8 -*-
"""Environment self-check with fix hints (no third-party dependencies)."""
import concurrent.futures as cf
import os
import sys
import tempfile

from . import giants_search as gs
from .report import resolve_data_dir

MIN_PY = (3, 9)

PROBES = [
    ("network: GitHub API", "https://api.github.com/rate_limit"),
    ("network: Hacker News", "https://hn.algolia.com/api/v1/search?query=test&tags=story&hitsPerPage=1"),
    ("network: Bilibili", "https://search.bilibili.com/all?keyword=test"),
]


def _check(name, ok, detail="", fix=""):
    return {"name": name, "ok": bool(ok), "detail": detail, "fix": fix}


def _probe(name, url, timeout):
    try:
        body = gs.fetch(url, timeout=timeout)
        return _check(name, len(body) > 0, "reachable")
    except Exception as e:  # noqa: BLE001 - probe failures are reported, not raised
        return _check(
            name,
            False,
            str(e)[:120],
            "Unreachable from this network — other sources still work; fall back to WebSearch `site:` queries here",
        )


def run_doctor(probe=False, data_dir=None, timeout=6):
    checks = []
    v = sys.version_info
    checks.append(
        _check(
            "python",
            (v.major, v.minor) >= MIN_PY,
            f"{v.major}.{v.minor}.{v.micro}",
            "Install Python 3.9+ and set pythonPath in cordis.patch.yml",
        )
    )
    try:
        toks = gs.query_tokens("AI 背单词 app")
        engine_ok = "背单" in toks and "ai" not in toks
        checks.append(_check("engine", engine_ok, "giants_search import + tokenizer", "Reinstall the bundle"))
    except Exception as e:  # noqa: BLE001
        checks.append(_check("engine", False, str(e)[:120], "Reinstall the bundle"))

    root = resolve_data_dir(data_dir)
    try:
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=str(root), prefix=".probe-", delete=False) as f:
            f.write("ok")
            probe_file = f.name
        os.unlink(probe_file)
        checks.append(_check("library", True, f"writable: {root}", ""))
    except Exception as e:  # noqa: BLE001
        checks.append(
            _check(
                "library",
                False,
                f"{root}: {str(e)[:100]}",
                "Set dataDir to a writable folder in the profile's cordis.patch.yml",
            )
        )

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    checks.append(
        _check(
            "github_token",
            True,
            "set (higher GitHub search limit)" if token else "not set (10 searches/min; optional)",
            "Optional: set githubToken in the plugin config or GITHUB_TOKEN in the environment",
        )
    )

    if probe:
        with cf.ThreadPoolExecutor(max_workers=len(PROBES)) as pool:
            checks.extend(pool.map(lambda p: _probe(p[0], p[1], timeout), PROBES))

    return {
        "ok": all(c["ok"] for c in checks),
        "checks": checks,
        "paths": {"dataDir": str(root)},
        "python": sys.version.split()[0],
        "probe": bool(probe),
    }
