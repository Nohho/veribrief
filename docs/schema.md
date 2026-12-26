# Data schema

One JSON file per issue per language: `data/YYYY-MM-DD.json` (Chinese) and
`data/YYYY-MM-DD-en.json` (English). `data/index.json` lists issue dates,
newest first; the shell loads the newest by default and supports
`#date=YYYY-MM-DD` permalinks and `#date=YYYY-MM-DD&lang=en`.

Site name, subtitle, category table, outlet registry, heat thresholds and
quota caps live in `config.json` — fork and edit that file to switch industry.

## Issue object

| Field | Type | Notes |
|---|---|---|
| `date` | string | `YYYY-MM-DD`, must match the filename |
| `lang` | string | `zh` or `en` |
| `sample` | bool | true shows the fictional-sample banner; remove for real issues |
| `quiet_day` | bool | true when no headline met the bar; the shell says so instead of padding |
| `headlines` | array | 1–3 items, or empty only when `quiet_day` is true |
| `industry_updates` | array | routine industry items |
| `warnings` | array | supply-chain warnings |
| `time_anchors` | array | confirmed future dates |

## Headline item

| Field | Type | Notes |
|---|---|---|
| `id` | string | stable event id, unique within the issue |
| `title` / `summary` | string | summary states the verified facts, not the rumor |
| `heat` | number | 0–100, see the rubric below |
| `categories` | string[] | ids from `config.json` categories |
| `prior` | string | what changed versus last time (see history search); empty if none |
| `sources` | array | at least 1; at least 2 when heat ≥ 90 |

## Industry update / warning item

`title`, `detail`, `category` (one id), `company` (may be empty), `sources`.
Warnings add `severity` (`high` | `medium` | `low`) and `deadline`
(`YYYY-MM-DD` or null — drop or renew expired deadlines, never leave them stale).

## Source object

```json
{ "outlet": "Inverter Watch", "date": "2026-01-06",
  "url": "https://news.example.com/story", "first_party": false }
```

- `outlet` must be registered in `config.json` `source_domains`, and the URL
  host must match the registered domain (`check-source-domains.py` enforces).
- `date` is the source's publication date, not the issue date. A report date
  is not an event date — verify which day the event actually happened.
- `first_party` is true only for the subject's own announcement/filing; the
  shell renders it as a First-party badge, everything else as Reposted.

## Heat rubric (0–100)

Score against the rubric, not by feel. Suggested bands — adapt to your beat,
but keep the floor and the multi-source rule:

| Band | Meaning |
|---|---|
| 90–100 | Industry-moving: major capacity/price/policy change, confirmed first-party |
| 85–89 | Headline-worthy: material change readers must act on this week |
| 70–84 | Industry update: real, but routine |
| < 70 | Warning/footnote material, or drop |

Hard rules, enforced by `check-fields.py`:

- Headlines require heat ≥ 85 (`config.json` `heat.headline_min`).
- Heat ≥ 90 requires ≥ 2 independent sources (`heat.multi_source_min`).
- Quiet days publish 1–2 headlines or none with `quiet_day: true`.
  Never inflate a score to fill the section.

## Quota caps

Enforced by `check-quota.py`, configured in `config.json` `quota`:
industry updates per outlet ≤ 3; warnings per category ≤ 3; warnings per
company ≤ 2; industry + warnings per outlet ≤ 5. Headlines are exempt —
the heat floor outranks quotas. Overflow items merge or move to warnings;
verified items are never silently deleted.
