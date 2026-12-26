# Daily workflow

VeriBrief is a template with an optional collection layer. The daily
issue is produced by you —
or by any AI agent you point at this repo — following the discipline below.
The gates exist because every rule here was learned from a real failure:
blank sections, mislabeled sources, stale numbers under a fresh date.

## 1. Collect and verify

Optional but recommended: let the collection layer gather candidates
from sources you follow, so the morning starts from a list instead of
a blank browser.

```bash
cp sources.example.json sources.json   # once: feeds, pages, HN, GitHub
python3 scripts/collect.py --since-hours 72
```

`sources.json` (gitignored — your followed sources stay private) lists
RSS/Atom feeds, plain web pages, Hacker News lists and GitHub repo
releases. Top-level `keywords.include` / `keywords.exclude` filter
candidates by title+summary — a declarative stand-in for profile
routing: include non-empty means only matches are kept. Output is
`candidates.json`, deduplicated by normalized URL and against the
last 30 days of issues (`--days` to change). One failing source warns
and is skipped.

Field reference: `feeds` / `pages` items take `name` + `url`;
`hackernews` items take `name`, `kind` (`top`/`new`/`best`) and
`limit`; `github_releases` items take `name`, `repo` (`owner/repo`)
and `limit`. Each candidate carries `title`, `url`, `source`,
`published` (ISO date or null), `summary`, `fetched_at`, plus
`undated: true` when the source gave no date and `score` for
Hacker News items.

Candidates are not verified items. Everything below still applies:

- Sweep your beat's sources for the last 24–72 hours. Keep a category table
  (`config.json`) and split it into tiers: Tier A checked daily, Tier B on
  rotation, so coverage is systematic instead of mood-driven.
- Every number needs a source and a date. If you cannot verify it, it does
  not go in. A stale-but-labeled figure beats an invented fresh one.
- Distinguish report date from event date. Stock moves, price changes and
  policy steps are routinely reported a day after they happen; check the
  weekday and cross-confirm with a second source before dating an event.

## 2. Score and select

- Score candidates against the heat rubric in [schema.md](schema.md).
  Headlines need heat ≥ 85; heat ≥ 90 needs ≥ 2 independent sources.
- Quiet day? Publish 1–2 headlines, or none with `quiet_day: true` and say
  so on the page. Never inflate scores to fill the section.
- Respect the quota caps: one outlet, category or company must not flood an
  issue. Merge overflow; never silently drop verified items.

## 3. Cite everything

- Every item carries at least one source object with a live, openable URL
  to the original text — not a homepage, not a search page.
- Mark `first_party` honestly: the subject's own announcement is first-party,
  everything else is reposted. Register each outlet's domain in
  `config.json` before first use; the domain gate rejects mismatches.

## 4. Check prior context

Before finalizing a headline, search past issues:

```bash
python3 scripts/history-search.py "company product price" --before 2026-01-07
```

If a real prior exists, fill the headline's `prior` field with the concrete
change ("lead time 10 → 14 weeks since Jan 5"). Candidates are not proof of
a relationship: open the cited issue and verify the original text first.
Nothing found, nothing written.

## 5. Write the issue

- Write `data/YYYY-MM-DD.json`, then the English edition
  `data/YYYY-MM-DD-en.json`. Translate fully — a residual scan is on you:
  no untranslated fragments, no invented source names in translation.
- Prepend the date to `data/index.json`.
- Expire old warnings: remove or renew deadlines that have passed.

## 6. Gate, then publish

```bash
./publish.sh --dry-run   # gates only
./publish.sh             # gates, commit, push (GitHub Pages serves the root)
```

Four gates, all pure standard-library Python:

| Gate | Catches |
|---|---|
| `check-sensitive.py` | credentials, contact info, your private word list (supplier names etc.) |
| `check-fields.py` | missing fields, heat floor, multi-source rule, blank sections |
| `check-source-domains.py` | citation URL not belonging to the claimed outlet |
| `check-quota.py` | one outlet/category/company flooding the issue |

After a successful publish, `python3 scripts/notify.py` pushes the
day's headlines and the site link to a generic webhook (Feishu /
DingTalk / Slack / Discord text templates; config in `notify.json`,
gitignored, or environment variables). Email and WeChat are
deliberately out of scope.

A gate failure aborts the publish. Fix the data, not the gate. If a rule
genuinely changes, change the gate and the schema doc in the same commit.
`check-quota.py --warn` exists for an observe-first month on a new beat.

## Using an AI agent

Point any capable agent at this repo and give it the standing brief:
collect, verify, score by the rubric, cite originals, check prior context,
write both language files, run the gates, publish only on green. The
template's job is to make the agent's output checkable — the gates are the
contract. Keep supplier names and other private data out of the repo:
`sensitive-words.txt` (gitignored) is where your private list lives.

## Switching industry

1. Edit `config.json`: site name, subtitle, category table, outlet registry.
2. Replace the sample issues in `data/` with your first real issue
   (delete `"sample": true`), update `data/index.json`.
3. Copy `sensitive-words.example.txt` to `sensitive-words.txt` and list
   what must never be published.
4. Enable GitHub Pages on the repo root. Done — the shell is config-driven.
