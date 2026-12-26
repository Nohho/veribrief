#!/usr/bin/env python3
"""Field-completeness gate: schema shape, heat floor, multi-source rule,
render-nonempty assertions. Usage: check-fields.py [data/YYYY-MM-DD.json ...]
Defaults to the latest issue (zh + en) from data/index.json."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def check_sources(item, where, errs):
    srcs = item.get("sources")
    if not isinstance(srcs, list) or not srcs:
        errs.append(f"{where}: sources missing or empty")
        return
    for i, s in enumerate(srcs):
        for k in ("outlet", "date", "url"):
            if not s.get(k):
                errs.append(f"{where}.sources[{i}]: {k} missing")
        if s.get("date") and not DATE_RE.match(s["date"]):
            errs.append(f"{where}.sources[{i}]: date not YYYY-MM-DD")
        if s.get("url") and not s["url"].startswith(("http://", "https://")):
            errs.append(f"{where}.sources[{i}]: url not http(s)")
        if not isinstance(s.get("first_party"), bool):
            errs.append(f"{where}.sources[{i}]: first_party must be bool")

def check(path, cfg):
    errs = []
    d = load(path)
    heat_min = cfg.get("heat", {}).get("headline_min", 85)
    multi_min = cfg.get("heat", {}).get("multi_source_min", 90)
    cat_ids = {c["id"] for c in cfg.get("categories", [])}
    for k in ("date", "lang", "headlines", "industry_updates", "warnings", "time_anchors"):
        if k not in d:
            errs.append(f"top-level field missing: {k}")
    if errs:
        return errs
    if not DATE_RE.match(d["date"]):
        errs.append("date not YYYY-MM-DD")
    headlines = d["headlines"]
    if not headlines and not d.get("quiet_day"):
        errs.append("headlines empty but quiet_day is not true (render would be blank)")
    if len(headlines) > 3:
        errs.append(f"headlines has {len(headlines)} items, max 3")
    seen_ids = set()
    for i, e in enumerate(headlines):
        w = f"headlines[{i}]"
        for k in ("id", "title", "summary", "heat", "categories"):
            if e.get(k) in (None, "", []):
                errs.append(f"{w}: {k} missing")
        heat = e.get("heat")
        if isinstance(heat, (int, float)):
            if not 0 <= heat <= 100:
                errs.append(f"{w}: heat {heat} out of 0-100")
            if heat < heat_min:
                errs.append(f"{w}: heat {heat} below headline floor {heat_min}")
            if heat >= multi_min and len(e.get("sources") or []) < 2:
                errs.append(f"{w}: heat {heat} >= {multi_min} requires >=2 sources")
        if e.get("id") in seen_ids:
            errs.append(f"{w}: duplicate headline id {e.get('id')}")
        seen_ids.add(e.get("id"))
        for c in e.get("categories") or []:
            if cat_ids and c not in cat_ids:
                errs.append(f"{w}: unknown category {c}")
        check_sources(e, w, errs)
    for section in ("industry_updates", "warnings"):
        for i, e in enumerate(d[section]):
            w = f"{section}[{i}]"
            for k in ("title", "detail", "category"):
                if not e.get(k):
                    errs.append(f"{w}: {k} missing")
            if cat_ids and e.get("category") not in cat_ids:
                errs.append(f"{w}: unknown category {e.get('category')}")
            if section == "warnings" and e.get("severity") not in ("high", "medium", "low"):
                errs.append(f"{w}: severity must be high|medium|low")
            if section == "warnings" and e.get("deadline") and not DATE_RE.match(e["deadline"]):
                errs.append(f"{w}: deadline not YYYY-MM-DD")
            check_sources(e, w, errs)
    for i, a in enumerate(d["time_anchors"]):
        if not DATE_RE.match(a.get("date", "")) or not a.get("label"):
            errs.append(f"time_anchors[{i}]: needs date (YYYY-MM-DD) and label")
    return errs

def main():
    cfg = load(ROOT / "config.json")
    files = [Path(a) for a in sys.argv[1:]]
    if not files:
        latest = load(ROOT / "data" / "index.json")["dates"][0]
        files = [ROOT / "data" / f"{latest}.json", ROOT / "data" / f"{latest}-en.json"]
    failed = False
    for f in files:
        errs = check(f, cfg)
        if errs:
            failed = True
            print(f"FAIL {f.name}")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"PASS {f.name}")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
