# VeriBrief

**带核实门禁的每日简报流水线，适用于任何行业。**
通用新闻雷达解决「读什么」，VeriBrief 解决「凭什么信」：
heat 量规与头条硬下限、条条引用原文并带一手/转载徽章、
防刷屏配额上限、前情检索，以及四道数据不对就中止发布的门禁。

为「出报给别人据此行动」的人而做：行业分析师、采购与供应链从业者、
垂直媒体小团队、企业内部情报岗。中英双语开箱即用，单文件静态站壳，
无构建步骤，GitHub Pages 直接跑。


## 与通用新闻雷达的差异

| 能力 | 通用新闻雷达 | VeriBrief |
|---|---|---|
| 多源采集（RSS / 网页 / Hacker News / GitHub releases） | ✓ | ✓（可选采集层，`scripts/collect.py`） |
| 关键词过滤 | ✓ | ✓（`sources.json` 声明式 include/exclude） |
| 去重 | ✓ | ✓（URL 规范化，并与往期简报比对） |
| 配额防刷屏 | ✓ | ✓ |
| 历史/前情检索 | ✓ | ✓（BM25 检索往期） |
| 发布后 Webhook 推送 | ✓ | ✓（`scripts/notify.py`） |
| 头条硬门槛（heat ≥ 85，平静日明示、不凑数） | — | ✓ |
| 头条多源交叉要求（heat ≥ 90） | — | ✓ |
| 引用原文 + 一手/转载徽章 | — | ✓ |
| 四道发布门禁，数据不对中止发布 | — | ✓ |
| 发布前敏感词扫描 | — | ✓ |

上半张表是入场券，下半张表才是重点。采集负责收录候选，
门禁决定什么能发。

## 三步上手（10 分钟）

1. **Fork** 本仓库。
2. **改 `config.json`**——站名、副标题、你的品类表、来源注册表；
   用你的第一期真实数据替换 `data/` 里的虚构示例，更新 `data/index.json`。
3. **对仓库根目录开启 GitHub Pages**。简报站即上线，
   支持 `#date=YYYY-MM-DD` 单期链接与 `&lang=en` 英文版。

之后每日发布：

```bash
./publish.sh --dry-run   # 跑四道门禁
./publish.sh             # 门禁 + 提交 + 推送 = 已发布
```

每日一期可手写，也可交给任意 AI agent 按常设任务生产——
见 [docs/workflow.zh-CN.md](docs/workflow.zh-CN.md)（编辑纪律）与
[docs/schema.zh-CN.md](docs/schema.zh-CN.md)（数据格式与 heat 量规）。

两件顺手的事：把自家供应商名等不能公开的词写进 `sensitive-words.txt`
（已被 .gitignore，不会进仓），敏感门禁每次发布自动扫；把每日流程设成
agent 的定时任务，即可全自动出刊——这正是它源自的那套生产系统的跑法。

## 可选采集层

不想每天到处找网站？关注源填一次，候选自动收录：

```bash
cp sources.example.json sources.json   # 你的关注源（已 gitignore）
python3 scripts/collect.py             # 生成 candidates.json
```

1. **填 `sources.json`**——RSS/Atom 订阅、普通网页、Hacker News
   （top/new/best）、GitHub 仓库 releases，可选关键词
   include/exclude 过滤。
2. **跑 `collect.py`**——写出 `candidates.json`，按规范化 URL 去重，
   并剔除近 30 天往期简报已发过的链接。单源失败只告警跳过，
   不拖累其他源。
3. **挑选、核实、发布**——你或 agent 从候选里选条目、逐条核实、
   写当日 JSON、照常过门禁。

采集只负责收录候选，不做任何核实：heat 打分、引用原文、四道门禁
与不用采集层时完全一致。发布后可用 `python3 scripts/notify.py`
把当日头条推到 webhook（内置飞书/钉钉/Slack/Discord 模板，
见 `notify.example.json`）。邮件与微信不在范围内。

## 仓库结构

```
index.html                  单文件站壳：头条 / 行业动态 / 预警 / 时间锚点
config.json                 站名、品类、来源注册表、门槛、配额
data/                       每期每语言一个 JSON（+ index.json）
scripts/check-sensitive.py  凭证、联系方式、私有词表
scripts/check-fields.py     schema、heat 下限、多源规则、空白区块防护
scripts/check-source-domains.py  引用 URL 须属于所声称的来源
scripts/check-quota.py      防刷屏配额（--warn 先观察一个月）
scripts/history-search.py   BM25 前情检索
scripts/collect.py          可选采集：订阅/网页/HN/GitHub -> candidates.json
scripts/notify.py           可选 webhook 推送当日头条
sources.example.json        关注源配置模板（复制为 sources.json）
notify.example.json         webhook 配置模板（复制为 notify.json）
publish.sh                  门禁 -> 提交 -> 推送
docs/                       schema + 工作流，中英双语
tests/selftest.py           门禁正反验证
```

所有脚本纯 Python 标准库——零依赖，fork 后没有东西会因环境而坏。

## 示例数据

自带期号是虚构的光伏逆变器行业（虚构公司、`example.com` 来源），
只为让 Pages 一开就有活站可看，数据与页面均有示例标注。
你的第一期真实数据落地后删掉即可。

## 支持边界

个人开源项目，尽力而为维护。欢迎 issue 与 PR；
不承诺手把手答疑。工作流文档就是手册——它答不了的问题，
值得作为文档 bug 提出来。

## 许可证

MIT，见 [LICENSE](LICENSE)。

---

English: [README.md](README.md).
