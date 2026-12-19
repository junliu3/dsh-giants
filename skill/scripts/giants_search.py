#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Entry point for the Shoulders of Giants skill.

Works from the repo checkout (`python/giants/` two levels up) and from an
installed standalone skill folder (`scripts/giants/` next to this file, built by
scripts/build-skill.mjs).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for cand in (
    HERE,
    os.path.abspath(os.path.join(HERE, "..", "python")),
    os.path.abspath(os.path.join(HERE, "..", "..", "python")),
):
    if os.path.isdir(os.path.join(cand, "giants")):
        if cand not in sys.path:
            sys.path.insert(0, cand)
        break

try:
    from giants.cli import search_main
except ImportError:
    sys.stderr.write(
        "找不到 giants 引擎。请保留仓库结构（skill/ 与 python/ 同级），"
        "或使用 scripts/build-skill.mjs 生成的独立技能目录。\n"
    )
    raise SystemExit(2)

if __name__ == "__main__":
    raise SystemExit(search_main())
