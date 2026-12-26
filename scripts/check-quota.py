#!/usr/bin/env python3
"""Quota gate: caps how much of one issue a single outlet / category / company
may occupy, so a noisy source cannot flood the page. Limits live in
config.json (quota). Headlines are exempt — the heat floor outranks quotas.
Usage: check-quota.py [--warn] [data/YYYY-MM-DD.json ...]
--warn prints violations but exits 0 (observe-first mode)."""
import json, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def outlets(items):
    c = Counter()
    for e in items:
        for s in e.get("sources") or []:
            c[s.get("outlet", "")] += 1
    return c

def check(path, quota):
    errs = []
    d = load(path)
    industry, warnings = d.get("industry_updates", []), d.get("warnings", [])
    for outlet, n in outlets(industry).items():
        if n > quota.get("industry_same_outlet", 3):
            errs.append(f"industry_updates: outlet '{outlet}' appears {n} times "
                        f"(cap {quota.get('industry_same_outlet', 3)})")
    for cat, n in Counter(e.get("category", "") for e in warnings).items():
        if n > quota.get("warnings_same_category", 3):
            errs.append(f"warnings: category '{cat}' appears {n} times "
                        f"(cap {quota.get('warnings_same_category', 3)})")
    for comp, n in Counter(e.get("company", "") for e in warnings if e.get("company")).items():
        if n > quota.get("warnings_same_company", 2):
            errs.append(f"warnings: company '{comp}' appears {n} times "
                        f"(cap {quota.get('warnings_same_company', 2)})")
    for outlet, n in outlets(industry + warnings).items():
        if n > quota.get("combined_same_outlet", 5):
            errs.append(f"industry+warnings: outlet '{outlet}' appears {n} times "
                        f"(cap {quota.get('combined_same_outlet', 5)})")
    return errs

def main():
    args = [a for a in sys.argv[1:] if a != "--warn"]
    warn_only = "--warn" in sys.argv[1:]
    cfg = load(ROOT / "config.json")
    files = [Path(a) for a in args]
    if not files:
        latest = load(ROOT / "data" / "index.json")["dates"][0]
        files = [ROOT / "data" / f"{latest}.json", ROOT / "data" / f"{latest}-en.json"]
    failed = False
    for f in files:
        errs = check(f, cfg.get("quota", {}))
        if errs:
            failed = True
            print(f"{'WARN' if warn_only else 'FAIL'} {f.name}")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"PASS {f.name}")
    sys.exit(0 if (warn_only or not failed) else 1)

if __name__ == "__main__":
    main()
