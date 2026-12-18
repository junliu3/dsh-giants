# 查询词配方（Query Recipes）

先用"字面想法"去搜，几乎总是搜不到或搜偏。先人做过的东西，往往是用**另一个名字**在卖、在开源、在晒。
把点子拆成 6 类词，每类出 1–3 个候选，挑 5–8 个最强的进检索；中文点子必须配英文词（很多先例只在英文世界存在）。

## 1. 六类词法

| 类别 | 要回答的问题 | 中文例（点子：AI 帮人记单词的小程序） | 英文例 |
|---|---|---|---|
| A 字面/名称 | 如果有人做同名产品，会叫什么？ | `AI 背单词`、`AI 单词小程序`、`智能记单词` | `AI vocabulary app`, `AI flashcard generator` |
| B 品类/替代/开源 | 它属于哪个品类？用户在拿谁做对比？ | `背单词 App 平替`、`背单词 小程序 开源` | `Anki alternative`, `spaced repetition app`, `open source vocabulary app` |
| C 问题/场景/吐槽 | 用户没做成这件事时会怎么抱怨、怎么求助？ | `背单词 坚持不下来`、`记不住单词 怎么办`、`背单词 没用` | `how to memorize vocabulary`, `why I quit Anki`, `vocabulary app reddit` |
| D 机制/技术/实现 | 懂行的人会用什么技术词描述它？ | `间隔重复`、`FSRS`、`LLM 生词本`、`Anki 插件` | `spaced repetition algorithm`, `FSRS`, `LLM generated mnemonics`, `Anki addon` |
| E 现成物/模板/套件 | 别人是不是已经做成了模板、课程、STL、套件在卖？ | `背单词 模板`、`背单词 词库`、`Anki 牌组` | `vocabulary Notion template`, `Anki deck`, `printable flashcard` |
| F 平台黑话/发现词 | 各平台的"我做了一个"、"求推荐"怎么说？ | `自制`、`自荐`、`求推荐`、`避雷`、`踩坑`、`独立开发`、`开源 求 star`、`教程` | `Show HN`, `I built`, `I made`, `launch`, `my side project`, `DIY`, `tutorial`, `awesome` |

组合规则：**B/D/E 类负责命中"做过的成品"，C/F 类负责命中"需求与吐槽"**。两类都要搜：只有成品没有吐槽 = 可能没需求；只有吐槽没有成品 = 可能是空白，也可能是没人愿意付钱。

## 2. 修饰词词库（拼在核心词后面）

- 找开源/代码：`open source`, `github`, `self-hosted`, `awesome <品类>`, `boilerplate`, `starter kit`, `开源`
- 找替代品：`alternative`, `alternatives to <X>`, `vs <X>`, `平替`, `替代`, `对比`
- 找教程/DIY：`tutorial`, `how to make`, `how I built`, `DIY`, `build`, `from scratch`, `教程`, `自制`, `手把手`
- 找现成商品：`buy`, `kit`, `template`, `STL`, `3D print`, `printable`, `remix`, `套件`, `模板`, `成品`, `售价`
- 找吐槽/需求：`problem with <X>`, `hate <X>`, `frustrated`, `wish there was`, `is there a tool that`, `太难用`, `有没有`, `求推荐`, `吐槽`
- 找商业验证：`pricing`, `lifetime deal`, `revenue`, `MRR`, `indie hacker`, `launch`, `融资`, `收费`

## 3. 中英转换要点

- **不要逐字直译，要译成"品类词"**：`哄睡` → `sleep sounds / white noise app`；`代取快递` → `package pickup service / campus delivery`；`自动追更` → `RSS automation / web monitor`。
- **英文品类词可以从"你会怎么在 Product Hunt / Reddit 上描述它"倒推**：`A tool that ___ for ___`。
- **中文圈特有形态要单独搜**：`小程序`、`公众号`、`浏览器插件`、`油猴脚本`、`微信机器人`、`飞书机器人`、`扣子/Coze 智能体`、`Dify 工作流`、`Notion 模板`、`Excel 模板`。
- **硬件/DIY 要搜材料和工艺词**：`3D printed`、`laser cut`、`ESP32`、`Arduino`、`Raspberry Pi`、`PCB`、`立创开源`、`建模`、`洞洞板`。
- 专有名词、缩写、型号（如 `FSRS`、`MCP`、`RAG`、`ESP32-S3`）原样保留，它们是最高信噪比的词。

## 4. 平台黑话速查

| 平台 | 高信号词/写法 |
|---|---|
| Hacker News | `Show HN`, `Ask HN`, `Launch HN`, `I built`, `weekend project` |
| Product Hunt | `launch`, `<品类> alternative`, `AI <任务>`, `for <人群>` |
| Reddit | `I built`, `I made`, `looking for`, `any recommendations`, `r/SomebodyMakeThis`, `r/AppIdeas`, `r/SideProject` |
| GitHub | `awesome-<品类>`, `topic:<词>`, `in:readme <词>`, `alternative`, 中文项目搜 `语言 关键词` |
| Bilibili / 抖音 / 小红书 | `平替`、`平替测评`、`自制`、`保姆级教程`、`开源`、`神器`、`避雷`、`手搓`、`DIY`、`桌面改造` |
| X / Threads | `I built`, `launch day`, `open source`, `building in public` |
| Indie Hackers / 独立开发 | `MRR`, `revenue`, `复盘`, `出海`, `独立开发者` |
| DIY / 3D 打印 | `I made`, `functional print`, `remix`, `STL`, `print in place`, `workbench`, `jig`, `bracket` |

## 5. 两个展开示例

**示例 A（软件/AI）**：点子 ="帮独立开发者监控竞品更新并写周报的工具"
- A：`竞品监控 工具`、`competitor monitoring tool`
- B：`Crayon alternative`、`Klue alternative`、`open source competitor tracking`
- C：`how to track competitor pricing changes`、`竞品动态 怎么追踪`
- D：`web page change detection`、`RSS diff monitor`、`LLM changelog summarizer`
- E：`changedetection.io`、`visualping`、`browserless`
- F：`Show HN competitor tracking`、`I built a competitor alert bot`
→ 送进脚本的前 4 个：`competitor monitoring tool`、`Crayon alternative`、`competitor tracking open source`、`竞品监控`

**示例 B（硬件/DIY）**：点子 ="能自动给猫倒粮并称重的桌面喂食器"
- A：`自动喂猫器`、`smart pet feeder`
- B：`automatic cat feeder DIY`、`pet feeder alternative`
- C：`cat feeder jammed`、`自动喂猫器 卡粮`
- D：`ESP32 pet feeder`、`load cell scale Arduino`、`stepper motor feeder`
- E：`cat feeder STL`、`3D printed pet feeder`、`PETG 喂食器`
- F：`I made`, `remix`, `homemade`
→ profile=hardware，脚本词：`automatic cat feeder`, `ESP32 pet feeder`, `cat feeder STL`, `自动喂猫器`

## 6. 质量规则

1. **先搜品类和机制，再搜字面名**：字面名只对"已经小有名气的同类"有效。
2. **一次不超过 8 个查询词**，按重要性排序（脚本对 GitHub / Reddit / npm 等只取前几个，靠前的词命中率最高）。
3. **第一轮命中 < 3 个相关结果时**：换 C 类问题词与更上位的品类词，再补 2 个查询词跑一次；仍为空，才在报告里写"本轮未发现"。
4. 报告里必须原样写出用过的查询词，方便用户复核与复跑。
