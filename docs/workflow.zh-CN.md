# 每日工作流

VeriBrief 是带可选采集层的模板。每日一期由你生产——或由你指派的任意 AI
agent 按下面的纪律生产。门禁之所以存在，是因为每条规则都来自真实
失败：区块空白、来源标错、旧数字顶着新日期。

## 1. 采集与核实

可选但推荐：让采集层先从你关注的来源收录候选，
早上从一张清单开始，而不是从空白浏览器开始。

```bash
cp sources.example.json sources.json   # 一次性：订阅、网页、HN、GitHub
python3 scripts/collect.py --since-hours 72
```

`sources.json`（已 gitignore，关注源不公开）列 RSS/Atom 订阅、
普通网页、Hacker News 榜单与 GitHub 仓库 releases。顶层
`keywords.include` / `keywords.exclude` 按标题+摘要过滤候选——
用声明式过滤实现 profile 路由的效果：include 非空时命中才收。
输出 `candidates.json`，按规范化 URL 去重，并剔除近 30 天往期
已发链接（`--days` 可调）。单源失败只告警跳过。

字段说明：`feeds` / `pages` 每项填 `name` + `url`；
`hackernews` 每项填 `name`、`kind`（`top`/`new`/`best`）与 `limit`；
`github_releases` 每项填 `name`、`repo`（`owner/repo`）与 `limit`。
每条候选含 `title`、`url`、`source`、`published`（ISO 日期或 null）、
`summary`、`fetched_at`；源站无日期时加 `undated: true`，
Hacker News 条目另带 `score`。

候选不等于已核实条目。下面的纪律一条不少：

- 扫你的行业来源近 24–72 小时动态。维护一张品类表（`config.json`），
  分层轮查：Tier A 每日查，Tier B 轮换查，覆盖靠制度不靠心情。
- 每个数字都要有来源和日期。核实不了的，不进简报。
  标注清楚的旧数，胜过编造的新数。
- 区分报道日与事件日。股价异动、价格变化、政策步骤常在次日才被
  报道；定事件日之前核对星期、找第二信源交叉确认。

## 2. 打分与选条

- 按 [schema.zh-CN.md](schema.zh-CN.md) 的 heat 量规打分。
  头条 heat ≥ 85；heat ≥ 90 须 ≥ 2 个独立来源。
- 平静日只发 1–2 条头条，或 `quiet_day: true` 发零条并在页面明示。
  绝不为凑满版面抬分。
- 遵守配额上限：单一来源、品类或公司不得刷屏一期。
  超限合并；已核实条目不许静默删除。

## 3. 条条有引用

- 每条至少一个来源对象，URL 指向可打开的原文——不是首页，
  不是搜索页。
- `first_party` 如实标：当事方自己的公告是一手，其余是转载。
  每个来源首次使用前先在 `config.json` 注册域名；
  域名门禁会拒绝不一致的引用。

## 4. 查前情

头条定稿前检索往期：

```bash
python3 scripts/history-search.py "公司 产品 价格" --before 2026-01-07
```

确有前情时，把具体变化写进头条的 `prior` 字段
（如「交期自 1 月 5 日的 10 周拉长至 14 周」）。
候选不等于关系成立：引用前打开往期原文核对。查不到，就不写。

## 5. 写当期数据

- 先写 `data/YYYY-MM-DD.json`，再写英文版 `data/YYYY-MM-DD-en.json`。
  翻译要全：残留扫描靠你自己——不许留未译片段，
  不许在翻译里臆加来源名。
- 把日期加到 `data/index.json` 最前面。
- 清理过期预警：已过 deadline 的摘除或续期。

## 6. 过门禁，再发布

```bash
./publish.sh --dry-run   # 只跑门禁
./publish.sh             # 门禁 + 提交 + 推送（Pages 服务仓库根目录）
```

四道门禁，全部纯标准库 Python：

| 门禁 | 拦什么 |
|---|---|
| `check-sensitive.py` | 凭证、联系方式、你的私有词表（供应商名等） |
| `check-fields.py` | 字段缺失、heat 下限、多源规则、区块空白 |
| `check-source-domains.py` | 引用 URL 不属于所声称的来源 |
| `check-quota.py` | 单一来源/品类/公司刷屏一期 |

发布成功后，`python3 scripts/notify.py` 可把当日头条与站链接
推到 generic webhook（飞书/钉钉/Slack/Discord 文本模板；
配置在 `notify.json`，已 gitignore，或用环境变量）。
邮件与微信明确不在范围内。

门禁失败即中止发布。修数据，不修门禁。规则确实要变时，
门禁与 schema 文档同一次提交一起改。
新行业先观察一个月可用 `check-quota.py --warn`。

## 用 AI agent 生产

把任意能干的 agent 指向这个仓库，给它常设任务：采集、核实、
按量规打分、引用原文、查前情、写中英两份数据、跑门禁、
全绿才发布。模板的作用是让 agent 的产出可核查——门禁就是合同。
供应商名等私有数据不要进仓库：私有词表放 `sensitive-words.txt`
（已 gitignore）。

## 换行业

1. 改 `config.json`：站名、副标题、品类表、来源注册表。
2. 用你的第一期真实数据替换 `data/` 里的示例（删掉 `"sample": true`），
   更新 `data/index.json`。
3. 把 `sensitive-words.example.txt` 复制为 `sensitive-words.txt`，
   列明绝不能公开的词。
4. 对仓库根目录开启 GitHub Pages。完成——站壳由配置驱动。
