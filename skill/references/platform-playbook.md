# 平台作战手册（Platform Playbook）

两条腿走路：
1. **脚本** `scripts/giants_search.py`：直连公开接口，返回结构化数据（热度、时间、许可）。覆盖 GitHub / Hacker News / Reddit / Bilibili / Hugging Face / npm / Hackaday / V2EX。
2. **WebSearch**：覆盖脚本够不着的平台。统一用 `site:` 语法或"平台名 + 关键词"的中文口语写法，中英文各查一遍。

每个平台都有"能查到的信号"和"坑"。**Script 报 error 的平台 ≠ 没人做过**，必须写明"本轮未覆盖/不可直达"。

---

## 1. 按点子类型选战场

| 点子类型 | profile | 必查（脚本） | 必查（WebSearch，示例写法） | 重点信号 |
|---|---|---|---|---|
| 软件 / App / 网站 / 浏览器插件 | `software` | github, hn, reddit, npm, v2ex, bilibili | `site:producthunt.com <kw>`、`site:x.com "<kw>"`、`site:reddit.com <kw>`、`<kw> 小红书`、`site:zhihu.com <kw>` | stars、最近 push、license、PH 评论里的吐槽、Reddit "I built" |
| AI 应用 / 模型 / Agent | `ai` | github, hn, reddit, huggingface, npm, bilibili | `site:huggingface.co/spaces <kw>`、`site:producthunt.com <kw>`、`site:x.com "<kw>" AI`、`awesome-<kw> site:github.com` | downloads/likes、是否已有套壳/工作流模板、开源权重可复用性 |
| 内容 / 自媒体 / 教育选题 | `content` | bilibili, v2ex, hn, reddit | `site:douyin.com <kw>`、`site:xiaohongshu.com <kw>`、`site:mp.weixin.qq.com <kw>`、`site:youtube.com <kw>`、`site:zhihu.com <kw>` | 同题内容数量与播放/点赞、高赞评论的"没讲透"之处、是否有供给缺口 |
| 硬件 / DIY / 创客 | `hardware` | github, hn, reddit, hackaday, bilibili, v2ex | `site:instructables.com <kw>`、`site:printables.com <kw>`、`site:makerworld.com <kw>`、`site:thingiverse.com <kw>`、`site:oshwhub.com <kw>`、`site:projecthub.arduino.cc <kw>`、`site:amazon.com <kw>` | 有没有现成 STL/套件/开源硬件、售价、难度、材料清单 |
| 实体商品 / 消费品牌 / 出海 | `business` | hn, reddit, github, v2ex | `site:amazon.com <kw>`、`site:kickstarter.com <kw>`、`site:etsy.com <kw>`、`<kw> 淘宝 1688`、`site:xiaohongshu.com <kw>`、`site:douyin.com <kw>` | 价格带、销量、评价数、差评关键词、众筹是否已有人做过 |
| B2B / SaaS / 服务 | `business` | hn, reddit, github | `site:producthunt.com <kw>`、`site:linkedin.com/company <kw>`、`site:g2.com <kw>`、`site:crunchbase.com <kw>`、`site:reddit.com/r/smallbusiness <kw>` | 谁已经在卖、定价页、融资、G2 差评 |
| 线下 / 活动 / 本地服务 | `business` | v2ex, bilibili | `site:dianping.com <kw>`、`site:xiaohongshu.com <kw>`、`site:douyin.com <kw>`、`<kw> 门店` | 同城供给密度、点评差评、笔记数量 |

`--profile all` 仅在想"全平台兜底"时用；默认按上表选，省时间也省限流额度。

---

## 2. 各平台细则

### GitHub（脚本 `github`）
- 信号：stars、forks、语言、license、最近 push 时间、archived、open issues。**更新停在一年前的项目，星再高也只能当"可复用的代码/教训"而不是"现成对手"。**
- 写法：脚本按 stars 排序。WebSearch 补充写法：`site:github.com <kw>`、`site:github.com "awesome <品类>"`、`site:github.com <kw> alternative`。
- 坑：未登录搜索接口 10 次/分钟（脚本每次最多花 4 个词）。设环境变量 `GITHUB_TOKEN` 可提额。中文词在 GitHub 命中的多是中文 README 的项目，别漏掉英文词。

### Hacker News（脚本 `hn`，Algolia 接口）
- 信号：points、评论数、发布年份。**评论数是需求强度计**：一篇 Show HN 有 100+ 评论，往往等于"大家想要这个，但对现有方案不满意"。
- WebSearch 补充：`site:news.ycombinator.com <kw>`、`Show HN <kw>`、`Ask HN <kw>`。
- 坑：适合英文/技术向点子；中文消费类点子命中率低，快速过。

### Reddit（脚本 `reddit`，经 pullpush 归档接口）
- 信号：score、评论数、subreddit、正文摘要（常含"我为什么做这个"和用户吐槽）。
- 热门 sub 定向查：`site:reddit.com/r/SideProject <kw>`、`r/SomebodyMakeThis`、`r/AppIdeas`（**"许愿池"子版，直接等于未满足需求**）、`r/selfhosted`、`r/3Dprinting`、`r/functionalprint`、`r/DIY`、`r/arduino`、`r/raspberry_pi`、`r/edtech`、`r/productivity`、`r/smallbusiness`。
- 坑：直连 reddit.com 的 JSON 在很多网络下被封，脚本走 pullpush 镜像，**可能慢或部分超时（状态会是 partial）**；超时就用 WebSearch `site:reddit.com <kw>` 补，并在覆盖表里写明。

### Product Hunt（只能 WebSearch）
- 写法：`site:producthunt.com <kw>`、`site:producthunt.com/products <kw>`、`"<kw>" producthunt launch`。
- 信号：上线年份、upvotes、评论区批评（"太贵/只支持 X/没有 Y"正是你的切口）。无公开搜索 API；官网 feed 只有最新几条，别用脚本刷。
- 坑：PH 上很多是营销页，必须点进去看定价与真实功能。

### Bilibili（脚本 `bilibili`，解析搜索页卡片）
- 信号：播放量、UP 主、发布日期。**同题视频多且播放高 = 内容供给饱和；全是老旧视频/播放低 = 可能没人讲清楚，也可能没需求。**
- WebSearch 补充：`site:bilibili.com <kw>`、`<kw> 教程 哔哩哔哩`。
- 坑：只到 1 页；"相关"结果可能混入无关热门视频，用标题逐条筛。

### 抖音（只能 WebSearch / 请用户配合）
- 写法：`site:douyin.com <kw>`、`抖音 <kw> 教程`、`抖音 <kw> 测评`、`<kw> 抖音 爆款`。
- 信号：是否存在同类账号/商品/教程，以及评论区风向（网页搜不到评论就退一步看搜索结果标题）。
- 坑：抖音搜索强登录，无法直接抓。**需要精确数据时告诉用户："在抖音 App 搜 `<kw>`，截前 10 条结果给我"**，再把截图内容并入证据。用户本机的 yt-dip_v2 只能下载已知视频，不能代替搜索。

### 小红书（只能 WebSearch / 请用户配合）
- 写法：`site:xiaohongshu.com <kw>`、`小红书 <kw>`、`<kw> 小红书 笔记`。
- 信号：笔记数量、点赞、评论区"求链接/求教程"= 需求；"智商税/避雷"= 现有方案不满。
- 坑：登录墙重，搜索引擎索引有限；必要时同样请用户 App 内搜一下截图。

### 微信公众号 / 视频号
- 写法：WebSearch 使用 `result_type="article"`（按公众号文章检索）并带关键词；或 `site:mp.weixin.qq.com <kw>`。
- 信号：是否已有成体系的课程/社群/工具号，阅读量（若可见）。适合判断中文市场"有没有人已经在教育市场"。

### 知乎 / 少数派 / 小众软件 / 酷安 / 52pojie（中文工具与方案社区）
- 写法：`site:zhihu.com <kw>`、`site:sspai.com <kw>`、`site:appinn.com <kw>`、`site:coolapk.com <kw>`、`site:52pojie.cn <kw>`。
- 信号：求推荐帖、平替对照、踩坑；52pojie 常有成品工具/脚本分享。

### X / Twitter（只能 WebSearch）
- 写法：`site:x.com <kw>`、`site:twitter.com <kw>`、`site:x.com "I built" <kw>`、`site:x.com "<kw>" open source`。
- 信号：builder 的 launch 推文、thread 里的架构复盘、评论区求链接。无免费 API，不要尝试脚本直连。

### Threads / Instagram / Facebook（只能 WebSearch）
- 写法：`site:threads.net <kw>` / `site:threads.com <kw>`；`site:instagram.com <kw>`；`site:facebook.com/groups <kw>`、`site:facebook.com <kw> group`。
- 信号：消费类需求的讨论热度、FB/IG 群组是否存在（社群 = 现成渠道）。互动数据通常抓不到，只记"存在性证据"。

### LinkedIn（只能 WebSearch）
- 写法：`site:linkedin.com/company <kw>`（谁已经在做这个生意）、`site:linkedin.com/posts <kw>`（从业者观点、招聘信号：招这个岗位 = 公司在押注这个方向）。
- 信号：B2B 赛道的竞争者、融资、团队规模。个人档案页会登录拦截，只用公司页/帖子页标题。

### Discord（不可直接检索）
- 现实：Discord 无公开搜索，聊天内容搜不到。别伪造结论。
- 替代入口：`site:disboard.org <kw>` 或 `<kw> discord server` 找公开社群/服务器邀请页；`site:discord.com/invite <kw>`；Reddit/X 上的"<产品> Discord"帖。
- 结论只能写到"存在 <kw> 相关社群"这一层；需要社群内情报时，建议用户加入后在 #showcase / #feedback 频道搜关键词。

### Medium / Substack / Indie Hackers / DEV（只能 WebSearch）
- 写法：`site:medium.com <kw>`、`site:substack.com <kw>`、`site:indiehackers.com <kw>`、`site:dev.to <kw>`。
- 信号：复盘文里的真实数字（MRR、转化率）、失败教训、作者在文末推的自家产品（可能就是巨人之一）。

### DIY / 创客社区
- Hackaday：脚本 `hackaday` + `site:hackaday.com <kw>`；看是否已有完整 project log 与原理图。
- Instructables：`site:instructables.com <kw>`；分步教程。
- Arduino Project Hub：`site:projecthub.arduino.cc <kw>`；现成接线图与代码。
- Adafruit Learn：`site:learn.adafruit.com <kw>`；成熟模块方案。
- 立创开源硬件平台：`site:oshwhub.com <kw>`；中文开源 PCB/原理图，直接可打样。
- 其他：`site:hackster.io <kw>`、`site:oshwa.org <kw>`、`site:github.com <kw> hardware`。

### 3D 打印社区
- 写法：`site:printables.com <kw>`、`site:makerworld.com <kw>`、`site:thingiverse.com <kw>`、`site:cults3d.com <kw>`、`site:myminifactory.com <kw>`、`site:grabcad.com <kw>`、`site:thangs.com <kw>`。
- 关键词要带打印圈词汇：`STL`、`3D print`、`printable`、`print in place`、`remix`、`functional print`、`3D打印`。
- 信号：已有模型数、下载/打印数、是否可 remix（很多模型带 license 限制，商用要看清楚）。有现成模型 → 直接下载/改模，省掉建模。
- 坑：这类站点多为 JS 渲染且反爬，脚本不覆盖，统一走 WebSearch；搜索结果标题里通常能看到模型名和站点。

### 资源 / 素材 / 模板社区
- 代码与脚本：`site:greasyfork.org <kw>`（油猴脚本）、`site:gitee.com <kw>`（国内开源）、`site:sourcegraph.com` 不常用。
- 模板与设计：`site:notion.so/templates <kw>`、`site:notion.com/templates <kw>`、`site:figma.com/community <kw>`、`site:canva.com/templates <kw>`、`site:zcool.com.cn <kw>`、`site:huaban.com <kw>`。
- 软件与资源：`site:52pojie.cn <kw>`、`site:appinn.com <kw>`、`site:coolapk.com <kw>`。
- 信号：模板/素材已经成熟 → 你的差异化在"流程/数据/服务"而不在"再做一个模板"。

### 电商 / 众筹（验证"有没有人已经在卖"）
- `site:amazon.com <kw>`、`site:etsy.com <kw>`、`site:kickstarter.com <kw>`、`site:indiegogo.com <kw>`、淘宝/1688/闲鱼搜 `<kw>`（WebSearch：`<kw> 淘宝`、`<kw> 1688 批发`）。
- 信号：价格带、评价数与差评词、是否已有众筹项目（众筹失败的项目也是宝贵教训）。1688 有货 = 可以直接拿货/贴牌，不一定要自己做。

### 学术 / 专利（硬件或"别人是不是已经发明过"时）
- `site:paperswithcode.com <kw>`、`site:arxiv.org <kw>`、`site:patents.google.com <kw>`。
- 信号：算法/结构的先例与公开实现。只在点子带技术新颖性时查，别默认全查。

---

## 3. WebSearch 操作要领

- 一次消息里并行发 3–6 个 WebSearch 调用（不同平台/不同语言），不要串行等。
- 搜索词按 `site:域名 关键词` 写；中文平台用中文口语词再补一条（如 `抖音 背单词 小程序 测评`）。
- 需要公众号/视频号内容时用 `result_type="article"`；需要看真实产品截图/界面时可用 `result_type="image"` 辅助（可选）。
- 搜索引擎的摘要只能当线索。**Top 3–6 个候选必须 WebFetch 打开原文/README/定价页核实**，并记录你实际看到的事实；打不开就标注"未核实（仅搜索结果标题）"。
- 查证时优先记录 6 件事：它是什么（一句话）、和你点子的相同点、关键差异、最近活跃时间、热度数字、许可/价格/变现方式。

## 4. 覆盖与诚实记录

- 报告的"搜索覆盖"表逐平台填：`入口（脚本/WebSearch/用户截图）`、`状态（ok/partial/error/未查）`、`命中数`、`备注（如超时）`。
- 脚本 `source_status` 里 `error` 的源：必须用 WebSearch 尝试同一平台的 `site:` 查询；仍失败才在报告写"未覆盖"。
- 结论置信度判定：
  - **高**：≥3 个必查平台命中且互相印证，核心候选已打开核实。
  - **中**：1–2 个平台有实质命中，或部分平台未覆盖但方向一致。
  - **低**：多数平台 error/未查，或只有"没搜到"这一条证据。
- 任何情况下不编造项目名、star 数、播放量、价格。没有数字就写"未核实"。
