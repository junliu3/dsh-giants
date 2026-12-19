# Contributing

Thanks for helping. This repo is deliberately small: a thin Node plugin layer, a
stdlib-only Python engine, Markdown playbooks, and offline tests.

## Layout

| Path | What lives there |
|---|---|
| `lib/` | DSH plugin: config, Python runner, the five `giants_*` tools |
| `python/giants/` | Search engine (parsers, orchestration, report library, doctor, CLI, MCP server) |
| `skill/` | Skill source: `SKILL.md` + `references/` + thin CLI shim; `scripts/build-skill.mjs` bundles it with the engine into `dist/shoulders-of-giants/` for Claude Code / Codex |
| `scripts/` | `check-manifest.mjs`, `selftest.mjs`, `doctor.mjs`, `build-skill.mjs`, `install-agents.mjs`, `mcp_server.py` |
| `tests/` | Offline `unittest` suite; network calls are always patched |

## Ground rules

- **Stdlib only** in `python/giants/` and Node built-ins only in `lib/`. No runtime dependencies.
- **One source of truth per concern.** Search logic lives in `python/giants/giants_search.py`; the skill's `scripts/giants_search.py` is only a launcher. Do not fork the logic there.
- **A failing source never aborts a run.** New sources must raise on failure and let `run()` record `error` / `partial` in `source_status`.
- **No secrets, no login-only scraping.** Only public endpoints that work without cookies. If a platform needs a login, it belongs in the playbook as a `WebSearch site:` recipe, not in the engine.
- **Tests never touch the network.** Add a fixture and patch `giants.giants_search.fetch`.
- **Tool output is part of the API.** Keep `{ text, ok, data }` and keep error messages actionable (`what failed` + `what to do`).

## Adding a data source

1. Write `search_<name>(query, limit, timeout)` in `python/giants/giants_search.py`, returning `make_item(...)` rows.
2. Register it in `SEARCHERS`, `ALL_SOURCES`, `SOURCE_LABEL`, `SOURCE_QUERY_CAP`, `SOURCE_TIMEOUT`, and the relevant `PROFILES`.
3. Add it to the `sources` enum in `lib/tools.js` (`giants_search` parameters) and mention it in `README.md` / `README_zh.md`.
4. Add a fixture test in `tests/test_sources.py` and an error-isolation expectation if it has a special failure mode.
5. Run everything below.

## Adding a platform (no public API)

Do not add scraping. Extend `skill/references/platform-playbook.md` with: how to
query it via `site:` syntax, what signal it gives, and the pitfalls. The model uses
the playbook with its own web-search tool.

## Checks to run before opening a PR

```bash
python -m compileall -q python/giants tests
python -m unittest discover -s tests -t . -v
node --check lib/config.js && node --check lib/runner.js && node --check lib/tools.js && node --check lib/index.js
node scripts/check-manifest.mjs
node scripts/selftest.mjs            # add --online for a real end-to-end search
node scripts/build-skill.mjs         # self-contained skill folder (also validates frontmatter)
node scripts/install-agents.mjs --dry-run
```

## Changing tool schemas

`check-manifest.mjs` enforces: names match `giants_snake_case`, unique, non-empty
descriptions, JSON object schema, `execute()`, `output.render`, a sane `timeoutMs`.
If you rename a tool, update `README.md`, `README_zh.md`, `CHANGELOG.md`, and
`scripts/selftest.mjs` in the same PR.

## Commit messages

Short imperative subject, optional body explaining *why*. Example:
`search: add huggingface source` / `fix(bilibili): keep play counts when stats render before the title`.
