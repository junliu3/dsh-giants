# dsh-giants

**English** | [简体中文](README_zh.md)

**站在巨人的肩膀上 · Shoulders of Giants** — checks whether someone has already built your idea before you spend a week building it. One engine, three front doors: a [DeepSeek Harness](https://github.com/deepseek-ai) plugin, a **Claude Code / Codex skill**, and an **MCP server** (`shoulders-of-giants`) any MCP client can call.

Tell the model what you want to make. `dsh-giants` searches GitHub, Hacker News, Reddit, Bilibili, Hugging Face, npm, Hackaday and V2EX in parallel, walks the model through the platforms that have no public search API (Product Hunt, 抖音, 小红书, 公众号, X, LinkedIn, Threads, Discord, Substack, DIY / 3D-printing communities …), and produces a **prior-art due-diligence report**: who built it, how far they got, what you can reuse for free, what gap is actually left, and whether to build, fork, combine or walk away.

```
"我想做一个 X"
      │
      ├── playbook ......... 6 query families + per-platform playbook + report template
      ├── giants_search .... GitHub · HN · Reddit · Bilibili · HF · npm · Hackaday · V2EX   (8 public APIs, parallel)
      ├── model web search . Product Hunt · 抖音 · 小红书 · 公众号 · X · LinkedIn · Discord · DIY · 3D printing (site: recipes)
      ├── verify ........... open the top 3–6 candidates, record facts + numbers
      └── giants_save_report → 巨人报告.md   (buckets · comparison matrix · gap attribution · verdict)
```

## Features

- **Three front doors, one engine** — DeepSeek Harness plugin (`dsh-giants`), Claude Code / Codex skill (`shoulders-of-giants`), and an MCP stdio server; all three share the same `python/giants/` engine and the same five tools.
- **Eight sources in one call** — GitHub stars/license/last-push, HN points/comments, Reddit score/subreddit, Bilibili plays/author/date, Hugging Face downloads, npm monthly downloads, Hackaday projects, V2EX threads. No keys required; `GITHUB_TOKEN` is optional for a higher GitHub limit.
- **Failure is data, not an error** — a timeout or 403 on one site shows up as `partial` / `error` in `source_status`; the other sources still return. The report must say which platforms were not covered instead of pretending nobody built it.
- **Model-usable method, not just search** — `giants_playbook` serves the 6-step workflow, six query families (literal / category / complaint / mechanism / template / platform slang), per-platform `site:` recipes and the report template. The bundled `skill/` folder is the same method as a standalone skill.
- **Honest verdicts** — every report ends with one of five calls: ① use it ② fork / reskin ③ combine building blocks ④ differentiated build ⑤ stay out / change angle. "Make the UI prettier" is rejected as a fake differentiator.
- **Zero runtime dependencies** — Node 20+ built-ins on the plugin side, Python 3.9+ standard library in the engine. No venv, no `pip install`, no ffmpeg.
- **Reports you can revisit** — every search run and every saved report lands in a per-item folder under the DSH data directory, with a strict id scheme.
- **No UI, no telemetry** — config lives in `cordis.patch.yml`; nothing is sent anywhere except the queries you asked for.

## Requirements

- **DSH** 0.2.1-rc.2 or newer (tested on 0.2.1-rc.5)
- **Node.js** 20+
- **Python** 3.9+ on `PATH` (3.13 tested), or set `pythonPath` in config
- **Network access** to the public endpoints (GitHub API, HN Algolia, pullpush.io, Bilibili, Hugging Face, npm, Hackaday, sov2ex). Some networks reset Reddit/Bilibili; `npm run doctor` tells you.

## Installation

### 1. Get the code

```bash
git clone https://github.com/junliu3/dsh-giants.git
cd dsh-giants
```

### 2. Install into DSH

```bash
dsh plugin --profile desktop add "C:\path\to\dsh-giants"
```

Then make sure the profile lists it as a bundle — DSH only mounts plugins that are in `dsh.profile.bundles`:

```jsonc
// ~/.dsh/profiles/desktop/package.json
"dsh": { "profile": { "bundles": [ ..., "dsh-giants" ] } }
```

Restart DSH. Plugin trees are composed at boot.

### 3. Install without cloning

```bash
dsh plugin --profile desktop add github:junliu3/dsh-giants
# or
dsh plugin --profile desktop add https://codeload.github.com/junliu3/dsh-giants/tar.gz/refs/heads/main
```

### 4. Verify

Ask the model: *"check the giants search environment"* — or run it yourself:

```bash
npm run doctor
```

Checks: Python version, engine import + tokenizer, library write access, GitHub token (optional), network reachability of GitHub / HN / Bilibili. Each failed check carries a fix hint.

## Use with Claude Code & Codex

One command builds the self-contained skill folder and wires both agents (user scope; your project folders are untouched):

```bash
node scripts/install-agents.mjs
```

| What | Where |
|---|---|
| Claude Code personal skill | `~/.claude/skills/shoulders-of-giants/` |
| Codex personal skill | `~/.agents/skills/shoulders-of-giants/` |
| Claude Code MCP server | `claude mcp add --scope user shoulders-of-giants -- python <skill>/scripts/mcp_server.py` |
| Codex MCP server | `codex mcp add shoulders-of-giants -- python <skill>/scripts/mcp_server.py` (writes `[mcp_servers.shoulders-of-giants]` in `~/.codex/config.toml`) |

Flags: `--claude`, `--codex`, `--skills-only`, `--python <exe>`, `--dry-run`. The skill folder is assembled from `skill/` + `python/giants/` into `dist/shoulders-of-giants/` and needs nothing from this repo afterwards — only Python 3.9+.

Then restart the agent:

- **Claude Code** — invoke `/shoulders-of-giants`, or just describe the idea ("我想做一个…先看看有没有人做过"). MCP tools appear as `giants_search`, `giants_playbook`, `giants_save_report`, `giants_library`, `giants_doctor`; `claude mcp list` should show `√ Connected`.
- **Codex** — invoke `$shoulders-of-giants`, or just describe the idea. Skills are discovered from `~/.agents/skills/` (project scope: `.agents/skills/`) and picked by the `description` frontmatter; changes are detected automatically (restart if not).

Manual setup if you prefer not to run the installer:

```bash
node scripts/build-skill.mjs                    # → dist/shoulders-of-giants/
cp -r dist/shoulders-of-giants ~/.claude/skills/shoulders-of-giants
cp -r dist/shoulders-of-giants ~/.agents/skills/shoulders-of-giants
claude mcp add --scope user shoulders-of-giants -- python ~/.claude/skills/shoulders-of-giants/scripts/mcp_server.py
codex mcp add shoulders-of-giants -- python ~/.agents/skills/shoulders-of-giants/scripts/mcp_server.py
```

How the two layers divide the job: the **skill** is the method (6 steps, six query families, platform playbook, report template, verdicts) and can drive the bundled CLI script by itself; the **MCP server** is the deterministic engine (the same five tools as the DSH plugin, the same 8 public sources) so the model does not have to shell out. Use both or either. Without DSH, reports land in `~/.shoulders-of-giants/` (override with `GIANTS_DATA_DIR`); inside DSH the plugin keeps using `~/.dsh/data/giants/`.

## Usage

### In chat

| You say | What happens |
|---|---|
| "我想做一个帮人用 AI 记单词的小程序，先看看有没有人做过" | `giants_playbook(queries)` → `giants_search` → model web-searches the remaining platforms from the playbook → `giants_save_report` → verdict + 15-line summary |
| "这个点子会不会重复造轮子 / 竞品是谁 / 值不值得做" | Same flow; report contains 巨人地图, comparison matrix, gap attribution, reuse list, 3-day validation ideas |
| "之前查过哪些点子？" | `giants_library` `action: list` |
| "把上次那份巨人报告发我看看" | `giants_library` `action: read` |
| "这个插件能用吗 / 怎么没结果？" | `giants_doctor` |

### Tools

| Tool | Purpose | Key parameters |
|---|---|---|
| `giants_doctor` | Environment self-check with fix hints, optional live probe | `probe` |
| `giants_search` | Parallel prior-art search across 8 public sources; returns a Markdown digest with a source-status table, saves raw JSON/MD | `idea`, `queries[]`, `profile`, `sources[]`, `limit`, `timeoutSec` |
| `giants_playbook` | Reads the bundled method: workflow, query recipes, platform playbook, report template | `section: overview\|queries\|platforms\|report\|all` |
| `giants_save_report` | Saves a 巨人报告 Markdown into `reports/<date>-<slug>/report.md` + `meta.json` | `idea`, `markdown`, `slug` |
| `giants_library` | Lists or reads saved reports | `action: list\|read`, `keyword`, `limit`, `reportId` |

`giants_search` profiles: `software` (default)· `ai` · `hardware` · `content` · `business` · `all`. Each profile picks the sources that make sense for that kind of idea (e.g. `hardware` adds Hackaday; `ai` adds Hugging Face).

### Command line

The engine works without DSH. Run from `python/` (or put `python/` on `PYTHONPATH`):

```bash
cd python

python -m giants.cli search --idea "用 AI 帮人记单词的小程序" ^
  -q "AI 背单词" -q "AI vocabulary app" -q "Anki alternative" -q "spaced repetition app" ^
  --profile software --limit 8 --out ..\out\raw.json --md ..\out\raw.md

python -m giants.cli doctor --probe
python -m giants.cli doctor --json

# save a report from stdin (returns JSON)
python -m giants.cli save-report --idea "用 AI 记单词的小程序" --slug vocab < report.md
```

From the repo root, the skill launcher takes the same flags as `search`:

```bash
python skill/scripts/giants_search.py --idea "..." -q "..." --profile ai --md out/digest.md
```

Useful flags: `--profile`, `--sources github,hn,reddit`, `--limit`, `--timeout`, `--json` (print full JSON), `--quiet`.

Start the MCP stdio server by hand (this is what Claude Code / Codex launch):

```bash
python scripts/mcp_server.py             # from the repo root (or <skill>/scripts/mcp_server.py once installed)
python scripts/mcp_server.py --version
```

stdout carries JSON-RPC only; the ready line and tracebacks go to stderr.

## Output

Everything lands in one folder per item. Search runs keep raw evidence; reports keep the finished Markdown plus metadata.

```
~/.dsh/data/giants/
├── runs/
│   └── run-20261218-201500-ab12/
│       ├── giants_raw.json     full result: meta + items
│       └── giants_raw.md       digest the model reads (status table + items)
└── reports/
    └── 20261218-ai-video-clipper/
        ├── report.md           the 巨人报告 (sections 0–8)
        └── meta.json           id, idea, slug, created_at, chars
```

The library root is `~/.dsh/data/giants/` inside the DSH plugin. Without DSH (MCP server, skill CLI, `python -m giants.cli`) it defaults to `~/.shoulders-of-giants/` — override with `GIANTS_DATA_DIR` or `--data-dir`. The DSH plugin always passes its own path through `GIANTS_DATA_DIR`.

Report ids are `YYYYMMDD-<slug>` (slug: `[a-z0-9-]`, falls back to `idea`; same slug twice a day gets `-2`, `-3`). `giants_library` only accepts ids matching `^[a-z0-9][a-z0-9-]{1,64}$`, so a bad id cannot walk out of the folder.

## Configuration

No settings page by design — override values in the profile patch layer:

```yaml
# ~/.dsh/profiles/desktop/cordis.patch.yml
- id: dsh-giants
  config:
    dataDir: "D:\\research\\giants"
    defaultProfile: "software"
    defaultLimit: 8
    timeoutSec: 20
    githubToken: ""
```

Do **not** add an `insert` block here; the bundle layer (`cordis.patch.yml` in this repo) already provides it and duplicating the id breaks settings persistence.

| Key | Default | Meaning |
|---|---|---|
| `dataDir` | `~/.dsh/data/giants` | Library root (`runs/` and `reports/` live under it) |
| `pythonPath` | auto-detect | Interpreter to spawn; auto tries `python`, `py -3`, `python3` |
| `defaultProfile` | `software` | Source bundle when a tool call omits `profile` |
| `defaultLimit` | `8` | Max results kept per source (1–15 in tool calls) |
| `timeoutSec` | `20` | Per-request timeout passed to the engine (5–45) |
| `searchTimeoutMs` | `120000` | Hard limit for one whole search |
| `githubToken` | empty | Optional; raises GitHub search limit (or set `GITHUB_TOKEN`) |

## How it works (the 6-step method)

1. **Idea Brief** — reduce the request to 核心任务 / 用户场景 / 形态 / 关键机制 / 假设. No interrogating the user; state assumptions in section 0.
2. **Six query families** — literal name, category & alternatives, complaints, mechanism & tech, templates / kits, platform slang. Chinese ideas must be paired with English category words.
3. **Scan wide** — `giants_search` for the eight API sources; model web search with `site:` recipes for Product Hunt, 抖音, 小红书, 公众号, X, LinkedIn, Facebook, Threads, Instagram, Discord, Medium, Substack, Indie Hackers, maker / 3D-print / e-commerce / patent sites.
4. **Verify** — dedupe across platforms, then open the top 3–6 and record what it is, same bits, key differences, recent activity, numbers, license/price. Unopened = "未核实".
5. **Analyse** — four buckets (almost identical / same category different route / adjacent building blocks / not found), comparison matrix, gap attribution ("why didn't it solve your case?"), reuse list (code, templates, tutorials, suppliers, communities), differentiation hypotheses anchored in user / scenario / mechanism / channel / cost.
6. **Verdict + report** — save the report, reply with a ≤15-line summary: verdict, top 3 giants, what you saved, wedge, next 3 actions, coverage & confidence.

| Verdict | When | Advice |
|---|---|---|
| ① use it | An active match ≥80%, acceptable price/license | "Don't build it; use X." |
| ② fork / reskin | A or B bucket has an open-source / extensible base, single gap | "Fork X, change Y only." |
| ③ combine | Capabilities sit in 2–3 existing building blocks | "Connect A and B." |
| ④ differentiated build | Structural gap (pricey, closed, stale, too complex, only big clients) + demand evidence | "Build it, but only the wedge." |
| ⑤ stay out / change angle | Saturated with mature free/open + commercial options, or no demand signal | "Change to an adjacent angle." |

## Data sources & platforms

| Source | Engine (direct) | Accessed via model web search (`site:` recipes in playbook) |
|---|---|---|
| Code / packages | GitHub, npm, Hugging Face | Gitee, PyPI, V2EX, Greasy Fork |
| Communities / demand | Hacker News, Reddit (pullpush), V2EX | Product Hunt, Indie Hackers, 知乎, X, Threads, Medium, Substack, DEV, LinkedIn, Facebook, Discord (existence only) |
| Chinese content | Bilibili | 抖音, 小红书, 微信公众号, 视频号 |
| DIY / hardware | Hackaday | Instructables, Arduino Project Hub, 立创开源, Printables, MakerWorld, Thingiverse, Cults3D, MyMiniFactory, GrabCAD, Thangs |
| Commerce / validation | — | Amazon, Etsy, Kickstarter, Indiegogo, 淘宝 / 1688 / 闲鱼; paperswithcode, arXiv, Google Patents |

Platforms that cannot be searched directly (登录墙 / 无公开搜索) are documented honestly in `skill/references/platform-playbook.md` — e.g. Discord only confirms that a community exists, 抖音 and 小红书 fall back to `site:` search or ask the user for a screenshot.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Tools never appear | Is `dsh-giants` in `dsh.profile.bundles`? Restart DSH after editing |
| `PYTHON_MISSING` | Install Python 3.9+ on `PATH`, or set `pythonPath` to `python.exe` |
| `ENGINE_TIMEOUT` | Fewer queries, or `sources: ["github","hn","reddit"]` to shrink the bundle; the slowest source is usually Reddit |
| A row says `error` or `partial` | Normal on restricted networks. The model should cover that platform via `site:` search; the report must list it under coverage |
| GitHub `403` / rate limited | Unauthenticated search API allows 10 requests/min; don't run twice within a minute, or set `githubToken` |
| `doctor` library check fails | Set `dataDir` to a writable folder in `cordis.patch.yml` |
| Saved report is missing | DSH: `~/.dsh/data/giants/reports/`; Claude Code / Codex: `~/.shoulders-of-giants/reports/`; report ids are printed by `giants_save_report` |
| Claude Code / Codex don't see the skill or tools | Re-run `node scripts/install-agents.mjs`, restart the agent, then check `claude mcp list` / `codex mcp list` |
| Claude Code MCP shows failed to connect | Run `python ~/.claude/skills/shoulders-of-giants/scripts/mcp_server.py` by hand — it should print `MCP server v0.2.0 ready` and wait on stdin; if `python` is not found, re-install with `--python C://path//to//python.exe` |
| Skill fires in Claude Code but Codex ignores it | Codex matches on the frontmatter `description` (≤500 chars) and reads `~/.agents/skills/`; confirm the folder sits there (not `~/.codex/skills/` on current Codex) |

## Limitations

- **Search breadth is the model's job.** The engine covers 8 API sources; everything else depends on the DSH model's own web-search / fetch tools following the playbook.
- **Reddit goes through the pullpush.io mirror** because Reddit's own JSON is blocked on many networks. It is slow and occasionally times out — marked `partial`, not hidden.
- **No login-only content.** Search pages that require cookies (e.g. Bilibili member-only, 抖音 app search) are not scraped.
- **Numbers are from search APIs and may lag** (stars, plays, downloads are snapshots). Pricing and feature claims from search snippets must be opened and checked before the report treats them as fact.
- **The verdict is a judgement, not a guarantee.** It is only as good as the queries and the verification the model did; the report keeps the queries and raw evidence so you can re-run and audit it.
- One idea per run. No cross-run dedupe of giants.

## Repository layout & the standalone skill

`skill/` is the method; `scripts/build-skill.mjs` bundles it with the engine into one self-contained folder that Claude Code, Codex and WorkBuddy-style skill loaders can load as-is:

```
skill/                          # source, stays in the repo
├── SKILL.md                    # frontmatter: name shoulders-of-giants, description <= 500 chars
├── references/{query-recipes,platform-playbook,report-template}.md
└── scripts/giants_search.py    # CLI launcher
python/giants/                  # engine shared by DSH plugin, MCP server, CLI and skill
scripts/mcp_server.py           # launcher for the MCP stdio server
dist/shoulders-of-giants/       # built (git-ignored): SKILL.md + VERSION + references/ + scripts/{giants_search.py, mcp_server.py, giants/}
```

```bash
node scripts/build-skill.mjs    # rebuild dist/shoulders-of-giants/
cp -r dist/shoulders-of-giants ~/.claude/skills/shoulders-of-giants   # or .claude/skills/ inside a project
cp -r dist/shoulders-of-giants ~/.agents/skills/shoulders-of-giants   # Codex, or .agents/skills/ inside a project
```

The installed folder needs only Python 3.9+; both launchers find the bundled `scripts/giants/` package on their own.

## Contributing

Bug reports, new public sources and playbook improvements are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Run the same checks CI does:

```bash
python -m unittest discover -s tests -t . -v
node scripts/check-manifest.mjs
node scripts/selftest.mjs
```

Security issues: [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 junliu3.

## Credits

- [DeepSeek Harness](https://github.com/deepseek-ai) — the plugin host this was built for; layout conventions follow [dsh-video](https://github.com/junliu3/dsh-video).
- [Hacker News Algolia API](https://hn.algolia.com/api), [pullpush.io](https://pullpush.io), [sov2ex](https://www.sov2ex.com), [Hugging Face Hub API](https://huggingface.co/docs/hub/api), npm registry, Hackaday WP REST — the public endpoints this engine reads.

## Disclaimer

`dsh-giants` is a research aid. It reads public pages and search APIs, and it asks you to respect each site's terms of service and rate limits. Search results and model-written reports can be wrong or stale — check the linked sources before making a build / buy / invest decision. The authors are not responsible for how you use it.
