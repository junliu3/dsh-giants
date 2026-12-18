# dsh-giants

[English](README.md) | **简体中文**

**站在巨人的肩膀上 · Shoulders of Giants** —— 一个 [DeepSeek Harness](https://github.com/deepseek-ai) 插件：在你想做一个东西之前，先把全世界已经做过的翻一遍，看看做到哪了、有什么能直接抄、差异在哪、还值不值得做。

告诉模型你想做什么。`dsh-giants` 并行搜索 GitHub、Hacker News、Reddit、Bilibili、Hugging Face、npm、Hackaday、V2EX，再按手册引导模型用网页搜索补查没有公开接口的平台（Product Hunt、抖音、小红书、公众号、X、LinkedIn、Threads、Discord、Substack、DIY / 3D 打印社区……），最终产出一份**先例尽职调查报告**：谁做过、做到哪一步、哪些可以直接拿来用、真正的空白在哪、该做 / 该 fork / 该组合还是该劝退。

```
"我想做一个 X"
      │
      ├── playbook ......... 六类扩词 + 各平台检索手册 + 报告模板
      ├── giants_search .... GitHub · HN · Reddit · Bilibili · HF · npm · Hackaday · V2EX   （8 个公开接口，并行）
      ├── 模型联网搜索 ..... Product Hunt · 抖音 · 小红书 · 公众号 · X · LinkedIn · Discord · DIY · 3D 打印（site: 配方）
      ├── 查证 ............. 打开前 3–6 个候选，记录事实与数字
      └── giants_save_report → 巨人报告.md   （四桶 · 对比矩阵 · 缺口归因 · 判定）
```

## 特点

- **一次调用，八个数据源** —— GitHub 的 star / 许可 / 最近 push，HN 的 points / 评论，Reddit 的 score / 版块，B 站的播放 / UP 主 / 日期，Hugging Face 的下载量，npm 的月下载，Hackaday 的项目，V2EX 的帖子。无需任何密钥；`GITHUB_TOKEN` 可选，用来提高 GitHub 限额。
- **单源失败只是数据，不是报错** —— 某个站点超时或 403 会以 `partial` / `error` 出现在 `source_status` 里，其它源照常返回。报告必须写明「哪些平台没覆盖到」，而不是假装没人做过。
- **给模型的是方法论，不只是搜索** —— `giants_playbook` 提供 6 步工作流、六类查询词法（字面 / 品类 / 吐槽 / 机制 / 模板套件 / 平台黑话）、各平台 `site:` 配方和报告模板。附带的 `skill/` 目录是同一套方法打包成的独立技能。
- **诚实的五档判定** —— 每份报告以五选一收尾：① 直接用 ② 套壳/小改 ③ 组合积木 ④ 差异化自研 ⑤ 劝退/换角度。「界面更好看」这类伪差异会被拒绝。
- **零运行时依赖** —— 插件层只用 Node 20+ 内置模块，引擎只用 Python 3.9+ 标准库。不需要 venv、不需要 `pip install`、不需要 ffmpeg。
- **报告可回看** —— 每次检索的原始证据、每份保存的报告都按编号落在 DSH 数据目录下。
- **无界面、无遥测** —— 配置写在 `cordis.patch.yml`；除了你发起的查询，不向任何地方发送数据。

## 环境要求

- **DSH** 0.2.1-rc.2 或更新（在 0.2.1-rc.5 上测试）
- **Node.js** 20+
- **Python** 3.9+（已在 3.13 测试）在 `PATH` 里，或在配置里指定 `pythonPath`
- **能访问这些公开接口的网络**（GitHub API、HN Algolia、pullpush.io、Bilibili、Hugging Face、npm、Hackaday、sov2ex）。部分网络会重置 Reddit / B 站，`npm run doctor` 会告诉你。

## 安装

### 1. 获取代码

```bash
git clone https://github.com/junliu3/dsh-giants.git
cd dsh-giants
```

### 2. 装进 DSH

```bash
dsh plugin --profile desktop add "C:\path\to\dsh-giants"
```

然后确认 profile 把它列进了 bundle —— DSH 只会挂载 `dsh.profile.bundles` 里的插件：

```jsonc
// ~/.dsh/profiles/desktop/package.json
"dsh": { "profile": { "bundles": [ ..., "dsh-giants" ] } }
```

重启 DSH，插件树在启动时组装。

### 3. 不克隆直接装

```bash
dsh plugin --profile desktop add github:junliu3/dsh-giants
# 或者
dsh plugin --profile desktop add https://codeload.github.com/junliu3/dsh-giants/tar.gz/refs/heads/main
```

### 4. 验证

对模型说：*「检查一下站在巨人的肩膀上插件环境」*，或自己跑：

```bash
npm run doctor
```

检查项：Python 版本、引擎导入与分词器、报告库写权限、GitHub token（可选）、GitHub / HN / B 站 的联网可达性。每项失败都带修复提示。

## 使用

### 对话里

| 你说 | 发生什么 |
|---|---|
| 「我想做一个帮人用 AI 记单词的小程序，先看看有没有人做过」 | `giants_playbook(queries)` → `giants_search` → 模型按手册对其余平台联网搜索 → `giants_save_report` → 判定 + 15 行内摘要 |
| 「这个点子会不会重复造轮子 / 竞品是谁 / 值不值得做」 | 同一流程；报告包含巨人地图、对比矩阵、缺口归因、复用清单、3 天验证办法 |
| 「之前查过哪些点子？」 | `giants_library` `action: list` |
| 「把上次那份巨人报告发我看看」 | `giants_library` `action: read` |
| 「这个插件能用吗 / 怎么没结果？」 | `giants_doctor` |

### 工具

| 工具 | 作用 | 关键参数 |
|---|---|---|
| `giants_doctor` | 环境自检 + 修复提示，可选联网探测 | `probe` |
| `giants_search` | 并行查 8 个公开数据源，返回带状态表的 Markdown 摘要，并存原始 JSON/MD | `idea`、`queries[]`、`profile`、`sources[]`、`limit`、`timeoutSec` |
| `giants_playbook` | 读取方法论：工作流、扩词配方、平台手册、报告模板 | `section: overview\|queries\|platforms\|report\|all` |
| `giants_save_report` | 把巨人报告 Markdown 存进 `reports/<日期>-<slug>/report.md` + `meta.json` | `idea`、`markdown`、`slug` |
| `giants_library` | 列出或读取已保存的报告 | `action: list\|read`、`keyword`、`limit`、`reportId` |

`giants_search` 的 `profile`：`software`（默认）· `ai` · `hardware` · `content` · `business` · `all`。按点子类型选数据源组合（例如 `hardware` 加 Hackaday，`ai` 加 Hugging Face）。

### 命令行

引擎不依赖 DSH，在 `python/` 目录下运行（或把 `python/` 加进 `PYTHONPATH`）：

```bash
cd python

python -m giants.cli search --idea "用 AI 帮人记单词的小程序" ^
  -q "AI 背单词" -q "AI vocabulary app" -q "Anki alternative" -q "spaced repetition app" ^
  --profile software --limit 8 --out ..\out\raw.json --md ..\out\raw.md

python -m giants.cli doctor --probe
python -m giants.cli doctor --json

# 从标准输入保存报告（返回 JSON）
python -m giants.cli save-report --idea "用 AI 记单词的小程序" --slug vocab < report.md
```

在仓库根目录，技能入口接受与 `search` 相同的参数：

```bash
python skill/scripts/giants_search.py --idea "..." -q "..." --profile ai --md out/digest.md
```

常用参数：`--profile`、`--sources github,hn,reddit`、`--limit`、`--timeout`、`--json`（输出完整 JSON）、`--quiet`。

## 产出位置

每次检索、每份报告各占一个文件夹：

```
~/.dsh/data/giants/
├── runs/
│   └── run-20261218-201500-ab12/
│       ├── giants_raw.json     完整结果：meta + items
│       └── giants_raw.md       模型读的摘要（状态表 + 条目）
└── reports/
    └── 20261218-ai-video-clipper/
        ├── report.md           巨人报告正文（0–8 节）
        └── meta.json           id、idea、slug、created_at、chars
```

报告编号是 `YYYYMMDD-<slug>`（slug 只允许 `[a-z0-9-]`，为空时回退成 `idea`；同一天同一 slug 会得到 `-2`、`-3`）。`giants_library` 只接受匹配 `^[a-z0-9][a-z0-9-]{1,64}$` 的编号，坏编号无法跳出报告目录。

## 配置

没有设置页，直接在 profile patch 层覆盖：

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

**不要**在这里加 `insert` 块：本仓库的 `cordis.patch.yml` 已经提供，重复 id 会让设置无法保存。

| 配置 | 默认 | 含义 |
|---|---|---|
| `dataDir` | `~/.dsh/data/giants` | 报告库根目录（`runs/` 与 `reports/` 在其下） |
| `pythonPath` | 自动探测 | 要启动的解释器；自动依次尝试 `python`、`py -3`、`python3` |
| `defaultProfile` | `software` | 工具调用没传 `profile` 时的数据源组合 |
| `defaultLimit` | `8` | 每个数据源最多保留多少条（工具调用范围 1–15） |
| `timeoutSec` | `20` | 单次请求超时（5–45） |
| `searchTimeoutMs` | `120000` | 一次完整检索的硬上限 |
| `githubToken` | 空 | 可选；提高 GitHub 限额（也可设环境变量 `GITHUB_TOKEN`） |

## 工作流（6 步）

1. **收束点子（Idea Brief）** —— 归纳成 核心任务 / 用户场景 / 形态 / 关键机制 / 假设。不盘问用户，假设写在报告第 0 节。
2. **六类扩词** —— 字面名、品类与替代、吐槽、机制技术、模板套件、平台黑话；中文点子必须配英文品类词。
3. **广度扫描** —— `giants_search` 查 8 个接口源；模型用 `site:` 配方补查 Product Hunt、抖音、小红书、公众号、X、LinkedIn、Facebook、Threads、Instagram、Discord、Medium、Substack、Indie Hackers、创客 / 3D 打印 / 电商 / 专利站点。
4. **查证** —— 跨平台去重后打开前 3–6 个候选，记录是什么、相同点、关键差异、最近活跃、数字、许可/价格；没打开就标「未核实」。
5. **分析** —— 四桶归类（几乎一样 / 同类异路 / 邻近积木 / 未发现），对比矩阵，缺口归因（「它为什么没解决你的场景」），复用清单（代码、模板、教程、供应链、社群），落在 用户 / 场景 / 机制 / 渠道 / 成本 上的差异化假设。
6. **判定 + 报告** —— 保存报告，对话里给 ≤15 行摘要：判定、Top 3 巨人、省下的功、切口、下一步 3 件事、覆盖与置信度。

| 判定 | 触发条件 | 建议 |
|---|---|---|
| ① 直接用 | 有活跃且匹配 ≥80% 的方案，价格/许可可接受 | 「别做了，直接用 X」 |
| ② 套壳/小改 | A/B 桶有开源或可扩展底座，缺口单一 | 「fork X，只改 Y」 |
| ③ 组合积木 | 能力散在 2–3 个现成积木里，没人组合过 | 「把 A 和 B 接起来」 |
| ④ 差异化自研 | 存在结构性缺口（贵/闭源/停更/太复杂/只做大客户）且需求有证据 | 「值得做，但只做这个切口」 |
| ⑤ 劝退/换角度 | 成熟免费/开源 + 商业产品已覆盖且无结构性缺口，或没有需求信号 | 「换个相邻角度」 |

## 数据源与平台

| 类别 | 引擎直连 | 模型联网搜索补查（配方在手册里） |
|---|---|---|
| 代码 / 包 | GitHub、npm、Hugging Face | Gitee、PyPI、V2EX、油猴脚本 |
| 社区 / 需求 | Hacker News、Reddit（pullpush 镜像）、V2EX | Product Hunt、Indie Hackers、知乎、X、Threads、Medium、Substack、DEV、LinkedIn、Facebook、Discord（只能确认存在） |
| 中文内容 | Bilibili | 抖音、小红书、微信公众号、视频号 |
| DIY / 硬件 | Hackaday | Instructables、Arduino Project Hub、立创开源、Printables、MakerWorld、Thingiverse、Cults3D、MyMiniFactory、GrabCAD、Thangs |
| 商业 / 验证 | — | Amazon、Etsy、Kickstarter、Indiegogo、淘宝 / 1688 / 闲鱼；paperswithcode、arXiv、Google Patents |

无法直接检索的平台（登录墙 / 无公开搜索）在 `skill/references/platform-playbook.md` 里如实写明：例如 Discord 只能确认社群存在，抖音和小红书退到 `site:` 搜索或请用户截图。

## 常见问题

| 现象 | 处理 |
|---|---|
| 工具一直不出现 | `dsh-giants` 在 `dsh.profile.bundles` 里吗？改完要重启 DSH |
| `PYTHON_MISSING` | 安装 Python 3.9+ 并加入 `PATH`，或把 `pythonPath` 设为 `python.exe` 完整路径 |
| `ENGINE_TIMEOUT` | 减少查询词，或用 `sources: ["github","hn","reddit"]` 缩小范围；最慢的通常是 Reddit |
| 某一行是 `error` / `partial` | 受限网络下正常。模型应用 `site:` 搜索补查该平台，报告要在覆盖表里列出 |
| GitHub `403` / 限流 | 未登录搜索接口限 10 次/分钟；一分钟内别连跑两次，或设 `githubToken` |
| `doctor` 报告库检查失败 | 在 `cordis.patch.yml` 里把 `dataDir` 指到可写目录 |
| 找不到保存的报告 | 看 `~/.dsh/data/giants/reports/`；`giants_save_report` 会返回编号 |

## 局限

- **广度取决于模型**。引擎只覆盖 8 个接口源；其余平台依赖 DSH 模型自己的联网搜索 / 读取工具按手册执行。
- **Reddit 走 pullpush.io 镜像**（Reddit 官方 JSON 在很多网络下被阻断），较慢且偶尔超时 —— 会标 `partial`，不会藏起来。
- **不碰登录内容**。需要 cookie 的页面（B 站会员内容、抖音 App 内搜索）不抓取。
- **数字来自搜索接口，可能滞后**（star、播放、下载都是快照）。搜索摘要里的价格与功能描述，报告采信前必须打开页面核实。
- **判定是研判，不是保证**。它的质量取决于查询词和查证；报告保留查询词与原始证据，方便复跑和审计。
- 一次一个点子，不做跨次检索的巨人的去重。

## 作为独立技能

`skill/` 是同一套方法打包成的技能（适用于能读取 `SKILL.md` 的宿主，如 WorkBuddy）：

```
skill/
├── SKILL.md
├── references/{query-recipes,platform-playbook,report-template}.md
└── scripts/giants_search.py   # 启动器；需要本仓库的 ../python/giants
```

请保留仓库目录结构，让启动器能找到引擎；可以直接 `python skill/scripts/giants_search.py ...`，或把 `python/` 放到技能安装目录旁边。

## 参与贡献

欢迎报 bug、补公开数据源、改手册 —— 见 [CONTRIBUTING.md](CONTRIBUTING.md)。提交前跑一遍和 CI 相同的检查：

```bash
python -m unittest discover -s tests -t . -v
node scripts/check-manifest.mjs
node scripts/selftest.mjs
```

安全问题见 [SECURITY.md](SECURITY.md)。

## 许可

[MIT](LICENSE) © 2026 junliu3。

## 致谢

- [DeepSeek Harness](https://github.com/deepseek-ai) —— 本插件的宿主；目录与清单约定沿用 [dsh-video](https://github.com/junliu3/dsh-video)。
- [Hacker News Algolia API](https://hn.algolia.com/api)、[pullpush.io](https://pullpush.io)、[sov2ex](https://www.sov2ex.com)、[Hugging Face Hub API](https://huggingface.co/docs/hub/api)、npm registry、Hackaday WP REST —— 引擎读取的公开接口。

## 免责声明

`dsh-giants` 只是研究辅助。它读取公开页面与搜索接口，请遵守各站点的服务条款与频率限制。搜索结果和模型撰写的报告可能过时或出错 —— 在做「做 / 买 / 投」决定前，请点开报告里的链接自行核实。作者不对使用方式负责。
