#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Standalone entry point for the skill.

The real engine lives in ../../python/giants (shared with the DSH plugin).
Keep the repository layout intact, or run `python -m giants.cli search ...`
with python/ on PYTHONPATH.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PYDIR = os.path.abspath(os.path.join(HERE, "..", "..", "python"))
if PYDIR not in sys.path:
    sys.path.insert(0, PYDIR)

try:
    from giants.cli import search_main
except ImportError:
    sys.stderr.write(
        "找不到 giants 引擎。请保留仓库结构（skill/ 与 python/ 同级），"
        "或在仓库根目录运行：python -m giants.cli search ...\n"
    )
    raise SystemExit(2)

if __name__ == "__main__":
    raise SystemExit(search_main())
