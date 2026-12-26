#!/usr/bin/env python3
"""Sensitive-data gate: scans publishable files for credentials, contact info,
and your own private word list (supplier names, internal codenames — anything
that must never reach the public site).

Private words: put one term per line in sensitive-words.txt at repo root.
That file is gitignored and never published; see sensitive-words.example.txt.
Usage: check-sensitive.py [file ...]   (defaults: config.json + latest issue)"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS = [
    ("email address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("api key like", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("aws key id", re.compile(r"\bAKIA[A-Z0-9]{16}\b")),
    ("bearer token", re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("cn mobile number", re.compile(r"\b1[3-9]\d{9}\b")),
]

def private_words():
    p = ROOT / "sensitive-words.txt"
    if not p.exists():
        return []
    return [w.strip() for w in p.read_text(encoding="utf-8").splitlines()
            if w.strip() and not w.strip().startswith("#")]

def main():
    files = [Path(a) for a in sys.argv[1:]]
    if not files:
        latest = json.loads((ROOT / "data" / "index.json").read_text(encoding="utf-8"))["dates"][0]
        files = [ROOT / "config.json",
                 ROOT / "data" / f"{latest}.json",
                 ROOT / "data" / f"{latest}-en.json"]
    words = private_words()
    failed = False
    for f in files:
        text = f.read_text(encoding="utf-8")
        hits = [name for name, pat in PATTERNS if pat.search(text)]
        hits += [f"private word '{w}'" for w in words if w in text]
        if hits:
            failed = True
            print(f"FAIL {f.name}: " + ", ".join(hits))
        else:
            print(f"PASS {f.name}")
    if not words:
        print("note: sensitive-words.txt not found; only built-in patterns checked. "
              "Copy sensitive-words.example.txt to add your private list.")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
