#!/usr/bin/env python3
"""Source-domain gate: every citation's URL domain must match the domain
registered for its outlet in config.json (source_domains). Catches mislabeled
sources — a link that does not belong to the outlet it claims.
Usage: check-source-domains.py [data/YYYY-MM-DD.json ...]"""
import json, sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def check(path, registry):
    errs = []
    d = load(path)
    for section in ("headlines", "industry_updates", "warnings"):
        for i, e in enumerate(d.get(section, [])):
            for j, s in enumerate(e.get("sources") or []):
                w = f"{section}[{i}].sources[{j}]"
                outlet, url = s.get("outlet", ""), s.get("url", "")
                if outlet not in registry:
                    errs.append(f"{w}: outlet '{outlet}' not registered in config.json source_domains")
                    continue
                host = (urlparse(url).hostname or "").lower()
                want = registry[outlet].lower()
                if host != want and not host.endswith("." + want):
                    errs.append(f"{w}: outlet '{outlet}' expects domain {want}, url host is {host}")
    return errs

def main():
    cfg = load(ROOT / "config.json")
    registry = cfg.get("source_domains", {})
    files = [Path(a) for a in sys.argv[1:]]
    if not files:
        latest = load(ROOT / "data" / "index.json")["dates"][0]
        files = [ROOT / "data" / f"{latest}.json", ROOT / "data" / f"{latest}-en.json"]
    failed = False
    for f in files:
        errs = check(f, registry)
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
