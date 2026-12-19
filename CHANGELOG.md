# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions use SemVer.

## [0.2.0] — 2026-12-19

### Added

- **MCP server** (`python/giants/mcp_server.py` + `scripts/mcp_server.py`): stdio MCP server named `shoulders-of-giants` (newline-delimited JSON-RPC 2.0, stdlib only). Exposes `giants_search`, `giants_playbook`, `giants_save_report`, `giants_library`, `giants_doctor`; `initialize` returns workflow `instructions` so the model knows the 6 steps. Works with Claude Code, Codex CLI and any MCP client.
- **Claude Code / Codex skill packaging**: `scripts/build-skill.mjs` assembles a self-contained `dist/shoulders-of-giants/` (SKILL.md + references + CLI launcher + MCP launcher + bundled engine); `scripts/install-agents.mjs` installs it to `~/.claude/skills/` and `~/.agents/skills/` and registers the MCP server via `claude mcp add --scope user` and `codex mcp add`.
- Skill launchers now resolve the engine from either the repo layout or the bundled `scripts/giants/` package. `SKILL.md` frontmatter description tightened to ≤500 characters and mentions the MCP tools.
- npm scripts `build:skill`, `install:agents`; "Use with Claude Code & Codex" docs in `README.md` / `README_zh.md`.
- 12 new offline tests for the MCP server (JSON-RPC plumbing, every tool, subprocess stdio handshake) — 44 total.

### Changed

- Default library outside DSH is now `~/.shoulders-of-giants` (override: `GIANTS_DATA_DIR` or `--data-dir`). The DSH plugin is unchanged — it passes `~/.dsh/data/giants` explicitly through `GIANTS_DATA_DIR`.
- Version bumped to 0.2.0.

## [0.1.0] — 2026-12-18

First public release.

### Added

- **DSH plugin** (`dsh-giants`) with five tools:
  - `giants_doctor` — environment self-check (Python, engine, library write access, optional GitHub token, network probe for GitHub / HN / Bilibili) with fix hints.
  - `giants_search` — parallel prior-art search across 8 public sources, returns a Markdown digest with a source-status table and saves raw JSON/MD under the library.
  - `giants_playbook` — reads the bundled method: 6-step workflow, six query families, per-platform playbook, report template.
  - `giants_save_report` — saves a 巨人报告 Markdown into `reports/<date>-<slug>/` with `meta.json`.
  - `giants_library` — lists and reads saved reports.
- **Python engine** (`python/giants/`, stdlib only, Python 3.9+):
  - Sources: GitHub search API, Hacker News (Algolia), Reddit (pullpush mirror), Bilibili search page, Hugging Face models, npm registry, Hackaday (WP REST), V2EX (sov2ex).
  - Per-source isolation: timeouts / 403 / parse errors land in `source_status` as `partial` or `error`; a run never dies because one site did.
  - Query caps (GitHub 4 per run for the unauthenticated 10/min limit), URL dedupe, source-aware sorting, a light relevance guard that drops fuzzy-search noise for GitHub and npm.
  - Heuristic `detect_profile` / `auto_queries` so `--idea` alone works; `--profile` presets: `software`, `ai`, `hardware`, `content`, `business`, `all`.
  - Report library (`save-report`, `list_reports`, `read_report`) with strict report-id validation.
  - CLI: `python -m giants.cli <search|doctor|save-report>`.
- **Skill package** (`skill/`): `SKILL.md`, `references/query-recipes.md`, `references/platform-playbook.md`, `references/report-template.md`, and a thin `scripts/giants_search.py` launcher sharing the engine.
- **Playbook** covering GitHub, Hacker News, Reddit, Product Hunt, Bilibili, 抖音, 小红书, 微信公众号, 知乎, X, LinkedIn, Facebook, Threads, Instagram, Discord, Medium, Substack, Indie Hackers, Hackaday / Instructables / Arduino / 立创开源, Printables / MakerWorld / Thingiverse / Cults3D / MyMiniFactory, e-commerce / crowdfunding, academic / patents — with `site:` recipes, signals and pitfalls (and honest notes where a platform cannot be searched directly).
- **Verdicts** ① use it ② fork/reskin ③ combine building blocks ④ differentiated build ⑤ stay out / change angle.
- **Tests & CI**: 32 offline unit tests, manifest check, plugin self-test with fake ctx, optional `--online` live search; GitHub Actions on Node 20/22 × Python 3.9/3.12.
- **Docs**: `README.md` (English), `README_zh.md` (简体中文), `CONTRIBUTING.md`, `SECURITY.md`, issue/PR templates.
