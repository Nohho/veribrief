#!/usr/bin/env python3
"""Prior-context search: BM25 over past issues in data/, so a new headline can
state what changed versus last time. Chinese text is tokenized as character
bigrams; latin text as words. Pure standard library.

Usage: history-search.py "query terms" [--days 90] [--before YYYY-MM-DD] [--top 3] [--lang zh|en]

Candidates are not proof of a relationship: open the cited issue and verify
the original text before quoting any prior context."""
import argparse, json, math, re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CJK = re.compile(r"[一-鿿]+")
WORD = re.compile(r"[a-z0-9]+")

def tokenize(text):
    text = text.lower()
    toks = WORD.findall(text)
    for run in CJK.findall(text):
        toks += [run[i:i + 2] for i in range(len(run) - 1)] or [run]
    return toks

def load_items(lang, before, days):
    items = []
    cutoff = before - timedelta(days=days)
    for p in sorted((ROOT / "data").glob("*.json")):
        if p.name == "index.json":
            continue
        is_en = p.name.endswith("-en.json")
        if (lang == "en") != is_en:
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        issue_date = date.fromisoformat(d["date"])
        if issue_date >= before or issue_date < cutoff:
            continue
        for section in ("headlines", "industry_updates", "warnings"):
            for e in d.get(section, []):
                title = e.get("title", "")
                body = e.get("summary") or e.get("detail") or ""
                # title counts double
                toks = tokenize(title) * 2 + tokenize(body)
                items.append({"date": d["date"], "section": section,
                              "title": title, "toks": toks})
    return items

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--before", default=date.today().isoformat())
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--lang", default="zh", choices=["zh", "en"])
    args = ap.parse_args()

    items = load_items(args.lang, date.fromisoformat(args.before), args.days)
    if not items:
        print("no past items in range")
        return
    q = tokenize(args.query)
    n = len(items)
    df = Counter()
    for it in items:
        df.update(set(it["toks"]))
    avg_len = sum(len(it["toks"]) for it in items) / n
    k1, b = 1.5, 0.75
    scored = []
    for it in items:
        tf = Counter(it["toks"])
        score = 0.0
        for term in q:
            if term not in tf:
                continue
            idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
            denom = tf[term] + k1 * (1 - b + b * len(it["toks"]) / avg_len)
            score += idf * tf[term] * (k1 + 1) / denom
        if score > 0:
            scored.append((score, it))
    scored.sort(key=lambda x: -x[0])
    for score, it in scored[:args.top]:
        print(f"{it['date']} [{it['section']}] {it['title']}  (score {score:.2f})")
    if not scored:
        print("no matches")

if __name__ == "__main__":
    main()
