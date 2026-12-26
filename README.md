# VeriBrief

**A verified daily briefing pipeline for any industry.**
Generic news radars solve *what to read*. VeriBrief solves *why you can trust it*:
a heat-scored headline floor, mandatory original-source citations with
first-party/reposted badges, quota caps against source flooding, prior-context
search, and four publish gates that abort the release when the data is wrong.

Built for people who publish a briefing others act on — industry analysts,
procurement and supply-chain staff, vertical-media teams, in-house intel desks.
Bilingual (Chinese/English) out of the box, single static HTML shell,
no build step, GitHub Pages ready.


## Why not a generic news radar?

| Capability | General news radars | VeriBrief |
|---|---|---|
| Multi-source collection (RSS / web pages / Hacker News / GitHub releases) | ✓ | ✓ (optional layer, `scripts/collect.py`) |
| Keyword filtering | ✓ | ✓ (declarative include/exclude in `sources.json`) |
| Deduplication | ✓ | ✓ (normalized URLs, also against past issues) |
| Quota caps against source flooding | ✓ | ✓ |
| History / prior-context search | ✓ | ✓ (BM25 over past issues) |
| Webhook push after publish | ✓ | ✓ (`scripts/notify.py`) |
| Headline hard floor (heat ≥ 85, quiet days declared, no padding) | — | ✓ |
| Multi-source requirement for top headlines (heat ≥ 90) | — | ✓ |
| Original-source citation + first-party/reposted badge | — | ✓ |
| Four publish gates that abort on bad data | — | ✓ |
| Sensitive-word scan before publish | — | ✓ |

The first block is table stakes; the second block is the point. Collection
gathers candidates — the gates decide what may be published.

## Quick start (10 minutes)

1. **Fork** this repo.
2. **Edit `config.json`** — site name, subtitle, your category table,
   your outlet registry. Replace the fictional sample issues in `data/`
   with your first real issue and update `data/index.json`.
3. **Enable GitHub Pages** on the repo root. Your briefing site is live,
   with `#date=YYYY-MM-DD` permalinks and `&lang=en` for the English edition.

Then publish daily:

```bash
./publish.sh --dry-run   # run the four gates
./publish.sh             # gates + commit + push = published
```

The daily issue can be written by hand or by any AI agent you point at the
repo — see [docs/workflow.md](docs/workflow.md) for the standing brief and
the editorial discipline, and [docs/schema.md](docs/schema.md) for the data
format and heat rubric.

Two handy extras: put names that must never go public (your own suppliers,
say) in `sensitive-words.txt` — it is gitignored, never enters the repo,
and the sensitive-data gate scans for them on every publish. And schedule
the daily workflow as a standing agent task for fully automatic issues —
that is how the production system this template came from runs.

## Optional collection layer

Don't want to hunt websites every morning? Follow sources once, collect
candidates automatically:

```bash
cp sources.example.json sources.json   # your followed sources (gitignored)
python3 scripts/collect.py             # -> candidates.json
```

1. **Fill `sources.json`** — RSS/Atom feeds, plain web pages, Hacker News
   (top/new/best), GitHub repo releases, plus optional keyword
   include/exclude filters.
2. **Run `collect.py`** — it writes `candidates.json`, deduplicated by
   normalized URL and against the last 30 days of published issues.
   One failing source warns and is skipped; it never blocks the rest.
3. **Pick, verify, publish** — you or your agent select from the
   candidates, verify each item, write the day's JSON, and run the gates
   as usual.

Collection only gathers candidates. It verifies nothing: heat scoring,
original-source citation and the four gates apply exactly as without it.
After publishing, `python3 scripts/notify.py` can push the day's
headlines to a webhook (Feishu / DingTalk / Slack / Discord templates
included; see `notify.example.json`). Email and WeChat are out of scope.

## What's inside

```
index.html                  single-file shell: headlines / industry / warnings / anchors
config.json                 site name, categories, outlet registry, thresholds, quotas
data/                       one JSON per issue per language (+ index.json)
scripts/check-sensitive.py  credentials, contact info, your private word list
scripts/check-fields.py     schema, heat floor, multi-source rule, blank-section guard
scripts/check-source-domains.py  citation URL must belong to the claimed outlet
scripts/check-quota.py      anti-flooding caps (--warn for an observe-first month)
scripts/history-search.py   BM25 prior-context search over past issues
scripts/collect.py          optional collection: feeds/pages/HN/GitHub -> candidates.json
scripts/notify.py           optional webhook push of the day's headlines
sources.example.json        followed-sources config template (copy to sources.json)
notify.example.json         webhook config template (copy to notify.json)
publish.sh                  gates -> commit -> push
docs/                       schema + workflow, English and Chinese
tests/selftest.py           gates accept sample data, reject broken fixtures
```

All scripts are pure Python standard library — no dependencies to install,
nothing to break when you fork.

## Sample data

The bundled issues (a fictional solar-inverter beat, fictional companies,
`example.com` sources) exist so the site renders the moment Pages is on.
They are labeled as sample in the data and on the page. Delete them when
your first real issue lands.

## Support boundary

This is a personal open-source project, maintained best-effort. Issues and
PRs are welcome; hand-holding setup support is not promised. The workflow
doc is the manual — if it doesn't answer your question, that's a doc bug
worth filing.

## License

MIT — see [LICENSE](LICENSE).

---

中文说明见 [README.zh-CN.md](README.zh-CN.md)。
