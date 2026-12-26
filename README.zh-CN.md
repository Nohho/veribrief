# VeriBrief

**带核实门禁的每日简报流水线，适用于任何行业。**
通用新闻雷达解决「读什么」，VeriBrief 解决「凭什么信」：
heat 量规与头条硬下限、条条引用原文并带一手/转载徽章、
防刷屏配额上限、前情检索，以及四道数据不对就中止发布的门禁。

为「出报给别人据此行动」的人而做：行业分析师、采购与供应链从业者、
垂直媒体小团队、企业内部情报岗。中英双语开箱即用，单文件静态站壳，
无构建步骤，GitHub Pages 直接跑。


## 与通用新闻雷达的差异

| | 通用雷达 | VeriBrief |
|---|---|---|
| 选条 | 你的品味/关键词 | heat 量规硬下限（≥85），平静日明示、不凑数 |
| 可信度 | 有链接算运气 | 条条引用原文；一手/转载徽章；来源域名门禁 |
| 版面平衡 | 声音最大的来源赢 | 同来源/品类/公司配额上限 |
| 记忆 | 每天孤立 | BM25 前情检索：头条写明与上次比变了什么 |
| 失败方式 | 静默出错 | 门禁不过，中止发布 |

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
