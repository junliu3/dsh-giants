# -*- coding: utf-8 -*-
"""Command line entry:  python -m giants.cli <search|doctor|save-report> ..."""
import argparse
import json
import os
import sys

from . import __version__
from .doctor import run_doctor
from .giants_search import ALL_SOURCES, DEFAULT_TIMEOUT, PROFILES, build_result, to_markdown
from .queries import auto_queries, detect_profile
from .report import save_report


def _write(path, text):
    folder = os.path.dirname(os.path.abspath(path))
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _add_search_args(p):
    p.add_argument("--idea", default="", help="one-line description of the idea (report header / auto queries)")
    p.add_argument("-q", "--query", action="append", default=[], help="search query, repeatable; put the best first")
    p.add_argument("--profile", default=None, choices=sorted(PROFILES.keys()),
                   help="source bundle (default: heuristic from --idea, else software)")
    p.add_argument("--sources", default="", help="comma separated override, e.g. github,hn,reddit")
    p.add_argument("--limit", type=int, default=8, help="max results kept per source (default 8)")
    p.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="per-request timeout seconds")
    p.add_argument("--out", default="", help="write full JSON result here")
    p.add_argument("--md", default="", help="write Markdown digest here")
    p.add_argument("--quiet", action="store_true", help="do not print the Markdown digest to stdout")
    p.add_argument("--json", action="store_true", dest="json_stdout", help="print the full JSON result to stdout")


def _search_ns(argv, prog="giants search"):
    p = argparse.ArgumentParser(prog=prog, description="Shoulders of Giants multi-source prior-art search")
    _add_search_args(p)
    return p.parse_args(argv)


def run_search_args(args):
    queries = [q.strip() for q in args.query if q and q.strip()]
    idea = (args.idea or "").strip()
    if not queries:
        if not idea:
            raise ValueError("give at least one -q/--query, or an --idea to derive queries from")
        queries = auto_queries(idea)
        if not queries:
            raise ValueError("could not derive queries from --idea; pass -q explicitly")
    profile = args.profile or (detect_profile(idea) if idea else "software")
    if args.sources:
        sources = [s.strip().lower() for s in args.sources.split(",") if s.strip()]
        bad = [s for s in sources if s not in ALL_SOURCES]
        if bad:
            raise ValueError("unknown source(s): %s; available: %s" % (", ".join(bad), ", ".join(ALL_SOURCES)))
    else:
        sources = None

    result = build_result(
        idea=idea,
        queries=queries,
        profile=profile,
        sources=sources,
        limit=args.limit,
        timeout=args.timeout,
    )
    md = to_markdown(result)
    if args.out:
        _write(args.out, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if args.md:
        _write(args.md, md)
    if args.json_stdout:
        print(json.dumps(result, ensure_ascii=False))
    elif not args.quiet:
        print(md, end="")
    return 0


def search_main(argv=None):
    """Skill / standalone entry: old-style flags with no subcommand."""
    try:
        return run_search_args(_search_ns(argv))
    except ValueError as e:
        sys.stderr.write("error: %s\n" % e)
        return 2


def _cmd_search(argv):
    try:
        return run_search_args(_search_ns(argv))
    except ValueError as e:
        sys.stderr.write("error: %s\n" % e)
        return 2


def _cmd_doctor(argv):
    p = argparse.ArgumentParser(prog="giants doctor", description="check the environment for the prior-art search engine")
    p.add_argument("--probe", action="store_true", help="also probe network reachability of GitHub / HN / Bilibili")
    p.add_argument("--json", action="store_true", dest="json_stdout", help="print JSON")
    p.add_argument("--data-dir", default="", help="override the library root")
    p.add_argument("--timeout", type=int, default=6, help="probe timeout seconds (default 6)")
    args = p.parse_args(argv)
    report = run_doctor(probe=args.probe, data_dir=args.data_dir or None, timeout=args.timeout)
    if args.json_stdout:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print("giants doctor — %s (python %s)" % ("all checks passed" if report["ok"] else "problems found", report["python"]))
        for c in report["checks"]:
            print("  %s %-22s %s" % ("OK  " if c["ok"] else "FAIL", c["name"], c["detail"]))
            if not c["ok"] and c.get("fix"):
                print("       -> " + c["fix"])
        print("  library root: " + report["paths"]["dataDir"])
    return 0 if report["ok"] else 1


def _cmd_save_report(argv):
    p = argparse.ArgumentParser(prog="giants save-report", description="save a Markdown report read from stdin into the library")
    p.add_argument("--idea", required=True, help="the idea this report is about")
    p.add_argument("--slug", default="", help="short ascii slug used in the report id")
    p.add_argument("--data-dir", default="", help="override the library root")
    args = p.parse_args(argv)
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    try:
        meta = save_report(args.idea, raw, slug=args.slug or None, data_dir=args.data_dir or None)
        print(json.dumps({"ok": True, **meta}, ensure_ascii=False))
        return 0
    except Exception as e:  # noqa: BLE001 - report as JSON so the plugin layer can show it
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 1


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    argv = list(sys.argv[1:] if argv is None else argv)

    p = argparse.ArgumentParser(prog="giants", description="Shoulders of Giants prior-art search engine")
    p.add_argument("--version", action="version", version="%(prog)s " + __version__)
    sub = p.add_subparsers(dest="cmd")

    ps = sub.add_parser("search", help="run a multi-source search")
    _add_search_args(ps)

    sub.add_parser("doctor", help="environment self-check")

    pr = sub.add_parser("save-report", help="save a report (Markdown from stdin) into the library")

    if not argv:
        p.print_help()
        return 2
    if argv[0] in ("search", "doctor", "save-report"):
        cmd, rest = argv[0], argv[1:]
    else:
        # convenience: bare flags behave like `search`
        cmd, rest = "search", argv

    if cmd == "search":
        return _cmd_search(rest)
    if cmd == "doctor":
        return _cmd_doctor(rest)
    if cmd == "save-report":
        return _cmd_save_report(rest)
    p.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
