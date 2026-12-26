#!/usr/bin/env python3
"""Gate self-test: sample data must PASS every gate; deliberately broken
fixtures must FAIL each gate. Run: python3 tests/selftest.py"""
import copy, json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"

def run(script, *args):
    r = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr

def main():
    results = []
    def expect(name, cond, detail=""):
        results.append((name, cond))
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"\n{detail}"))

    sample = ROOT / "data" / "2026-01-06.json"
    sample_en = ROOT / "data" / "2026-01-06-en.json"
    base = json.loads(sample.read_text(encoding="utf-8"))

    for gate in ("check-fields.py", "check-source-domains.py",
                 "check-quota.py", "check-sensitive.py"):
        code, out = run(gate, sample, sample_en)
        expect(f"{gate} accepts sample data", code == 0, out)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        def fixture(name, mutate):
            d = copy.deepcopy(base)
            mutate(d)
            p = td / name
            p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            return p

        # fields: heat below floor
        p = fixture("low-heat.json", lambda d: d["headlines"][0].update(heat=70))
        code, out = run("check-fields.py", p)
        expect("check-fields rejects heat below floor", code == 1, out)

        # fields: heat >= 90 with single source
        p = fixture("single-source.json",
                    lambda d: d["headlines"][0].update(
                        sources=d["headlines"][0]["sources"][:1]))
        code, out = run("check-fields.py", p)
        expect("check-fields rejects heat>=90 single source", code == 1, out)

        # fields: empty headlines without quiet_day
        p = fixture("blank.json", lambda d: d.update(headlines=[]))
        code, out = run("check-fields.py", p)
        expect("check-fields rejects blank headlines", code == 1, out)

        # domains: outlet/domain mismatch
        def bad_domain(d):
            d["headlines"][0]["sources"][0]["url"] = "https://news.example.com/fake"
        p = fixture("bad-domain.json", bad_domain)
        code, out = run("check-source-domains.py", p)
        expect("check-source-domains rejects mismatched domain", code == 1, out)

        # quota: one outlet floods industry_updates
        def flood(d):
            item = copy.deepcopy(d["industry_updates"][0])
            d["industry_updates"] = [copy.deepcopy(item) for _ in range(5)]
        p = fixture("flood.json", flood)
        code, out = run("check-quota.py", p)
        expect("check-quota rejects outlet flooding", code == 1, out)
        code, out = run("check-quota.py", "--warn", p)
        expect("check-quota --warn reports but exits 0", code == 0 and "WARN" in out, out)

        # sensitive: credential pattern + private word
        p = fixture("leak.json",
                    lambda d: d["headlines"][0].update(
                        summary="contact ops@example.org token " + "ghp_" + "0" * 30))
        code, out = run("check-sensitive.py", p)
        expect("check-sensitive rejects email/token patterns", code == 1, out)

        words = ROOT / "sensitive-words.txt"
        backup = words.read_bytes() if words.exists() else None
        try:
            words.write_text("星澜能源\n", encoding="utf-8")
            code, out = run("check-sensitive.py", sample)
            expect("check-sensitive rejects private word", code == 1, out)
        finally:
            if backup is None:
                words.unlink(missing_ok=True)
            else:
                words.write_bytes(backup)

    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
