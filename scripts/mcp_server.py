#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Launch the Shoulders of Giants MCP stdio server.

Works from a repo checkout (`scripts/mcp_server.py` next to `python/giants/`)
and from an installed standalone skill folder (`scripts/mcp_server.py` next to
`scripts/giants/`).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for cand in (HERE, os.path.abspath(os.path.join(HERE, "..", "python"))):
    if os.path.isdir(os.path.join(cand, "giants")):
        if cand not in sys.path:
            sys.path.insert(0, cand)
        break

try:
    from giants.mcp_server import main
except ImportError:
    sys.stderr.write(
        "找不到 giants 引擎：请保留仓库结构（python/giants 与 scripts/ 同级），"
        "或运行 `python scripts/build-skill.mjs` 生成独立技能目录后再用其中 scripts/mcp_server.py。\n"
    )
    raise SystemExit(2)

if __name__ == "__main__":
    raise SystemExit(main())
