# 数据 schema

每期每种语言一个 JSON：`data/YYYY-MM-DD.json`（中文）、
`data/YYYY-MM-DD-en.json`（英文）。`data/index.json` 按新到旧列出期号日期；
站壳默认加载最新一期，支持 `#date=YYYY-MM-DD` 单期链接与
`#date=YYYY-MM-DD&lang=en` 英文版。

站名、副标题、品类表、来源注册表、heat 门槛、配额上限都在 `config.json`，
fork 后改这个文件即可换行业。

## 期号对象

| 字段 | 类型 | 说明 |
|---|---|---|
| `date` | string | `YYYY-MM-DD`，须与文件名一致 |
| `lang` | string | `zh` 或 `en` |
| `sample` | bool | true 时显示虚构示例横幅；真实出刊删掉 |
| `quiet_day` | bool | 无头条达标时为 true，站壳明示平静日、不凑数 |
| `headlines` | array | 1–3 条；为空仅当 `quiet_day` 为 true |
| `industry_updates` | array | 行业动态 |
| `warnings` | array | 供应链预警 |
| `time_anchors` | array | 已确认的未来日期 |

## 头条条目

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 稳定事件 id，期内唯一 |
| `title` / `summary` | string | summary 写已核实事实，不写传闻 |
| `heat` | number | 0–100，见下方量规 |
| `categories` | string[] | `config.json` 品类表中的 id |
| `prior` | string | 与上次相比的变化（见前情检索）；无则空 |
| `sources` | array | 至少 1 个；heat ≥ 90 时至少 2 个 |

## 行业动态 / 预警条目

`title`、`detail`、`category`（单个 id）、`company`（可空）、`sources`。
预警另加 `severity`（`high` | `medium` | `low`）与 `deadline`
（`YYYY-MM-DD` 或 null——过期 deadline 摘除或续期，不许挂着过期）。

## 来源对象

```json
{ "outlet": "逆变器观察", "date": "2026-01-06",
  "url": "https://news.example.com/story", "first_party": false }
```

- `outlet` 必须先在 `config.json` 的 `source_domains` 注册，URL 域名须与
  注册域名一致（`check-source-domains.py` 强制）。
- `date` 是来源的发布日期，不是期号日期。报道日不等于事件日——
  核实事件实际发生在哪一天。
- `first_party` 仅当来源是当事方自己的公告/文件时为 true，站壳显示
  「一手」徽章，其余显示「转载」。

## Heat 量规（0–100）

对照量规打分，不凭感觉。建议分带——可按你的行业调整，但下限与
多源规则别动：

| 分带 | 含义 |
|---|---|
| 90–100 | 行业级大事：重大产能/价格/政策变化，一手确认 |
| 85–89 | 够头条：读者本周需要据此行动的实质变化 |
| 70–84 | 行业动态：真实但常规 |
| < 70 | 预警/脚注素材，或舍弃 |

硬规则（`check-fields.py` 强制）：

- 头条 heat ≥ 85（`config.json` 的 `heat.headline_min`）。
- heat ≥ 90 须 ≥ 2 个独立来源（`heat.multi_source_min`）。
- 平静日只发 1–2 条头条，或 `quiet_day: true` 发零条并明示。
  绝不为凑满版面抬分。

## 配额上限

`check-quota.py` 强制，数值在 `config.json` 的 `quota`：
行业动态同来源 ≤ 3；预警同品类 ≤ 3；预警同公司 ≤ 2；
行业+预警同来源 ≤ 5。头条豁免——heat 门槛优先于配额。
超限条目合并或降入预警；已核实条目不许静默删除。
