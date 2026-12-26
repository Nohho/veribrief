#!/usr/bin/env python3
"""Gate self-test: sample data must PASS every gate; deliberately broken
fixtures must FAIL each gate. Run: python3 tests/selftest.py"""
import copy, json, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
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


    # ---- collection layer: local fixtures, no real network ----
    rss = """<?xml version="1.0"?><rss version="2.0"><channel>
      <item><title>Alpha inverter launch</title>
        <link>https://news.example.com/alpha?utm_source=x</link>
        <pubDate>Mon, 05 Jan 2026 08:00:00 GMT</pubDate>
        <description>Alpha summary</description></item>
      <item><title>Beta rumor</title>
        <link>https://news.example.com/beta</link>
        <description>Beta summary</description></item>
      <item><title>Alpha duplicate</title>
        <link>https://news.example.com/alpha</link>
        <description>dup</description></item>
    </channel></rss>"""
    atom = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
      <entry><title>Gamma release</title>
        <link href="https://wire.example.org/gamma"/>
        <published>2026-01-06T09:00:00Z</published>
        <summary>Gamma summary</summary></entry></feed>"""
    page = """<html><head><title>Delta Page</title>
      <meta name="description" content="Delta description"></head>
      <body><p>Delta body paragraph with enough text to be kept here.</p>
      </body></html>"""
    routes = {
        "/rss.xml": rss, "/atom.xml": atom, "/page.html": page,
        "/v0/topstories.json": json.dumps([1, 2]),
        "/v0/item/1.json": json.dumps(
            {"title": "HN Alpha story", "url": "https://example.com/hn1",
             "score": 42, "time": 1767600000}),
        "/v0/item/2.json": json.dumps(
            {"title": "Ask HN: Beta?", "score": 7, "time": 1767600000}),
        "/repos/o/r/releases": json.dumps(
            [{"name": "v1.0", "tag_name": "v1.0",
              "html_url": "https://github.com/o/r/releases/v1.0",
              "published_at": "2026-01-06T00:00:00Z", "body": "notes"}]),
    }

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = routes.get(self.path.split("?")[0])
            if body is None:
                self.send_response(404); self.end_headers(); return
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data)
        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            def collect(cfg, *extra):
                src = td / "sources.json"; out = td / "candidates.json"
                src.write_text(json.dumps(cfg), encoding="utf-8")
                code, log = run("collect.py", "--sources", src,
                                "--out", out, *extra)
                data = json.loads(out.read_text(encoding="utf-8")) \
                    if out.exists() else {"candidates": []}
                return code, log, data["candidates"]

            cfg = {"feeds": [{"name": "RSS", "url": base + "/rss.xml"},
                             {"name": "Atom", "url": base + "/atom.xml"}],
                   "pages": [{"name": "Page", "url": base + "/page.html"}],
                   "hackernews": [{"name": "HN", "kind": "top", "limit": 2,
                                   "api_base": base + "/v0"}],
                   "github_releases": [{"name": "GH", "repo": "o/r",
                                        "api_base": base}]}
            code, log, cands = collect(cfg)
            titles = [c["title"] for c in cands]
            expect("collect parses RSS+Atom+page+HN+GitHub",
                   code == 0 and "Alpha inverter launch" in titles
                   and "Gamma release" in titles and "Delta Page" in titles
                   and "HN Alpha story" in titles
                   and any(t.startswith("o/r") for t in titles), log)
            expect("collect dedupes normalized URLs",
                   titles.count("Alpha inverter launch") == 1
                   and "Alpha duplicate" not in titles, str(titles))
            hn = next(c for c in cands if c["title"] == "HN Alpha story")
            expect("collect keeps HN score and date",
                   hn.get("score") == 42 and hn["published"] is not None,
                   str(hn))
            beta = next(c for c in cands if c["title"] == "Beta rumor")
            expect("collect flags undated items",
                   beta["published"] is None and beta.get("undated") is True,
                   str(beta))

            cfg_kw = dict(cfg, keywords={"include": ["alpha"],
                                         "exclude": ["duplicate"]})
            code, log, cands = collect(cfg_kw)
            titles = [c["title"] for c in cands]
            expect("collect keyword include/exclude filter",
                   code == 0 and titles
                   and all("alpha" in t.lower() for t in titles), str(titles))

            cfg_bad = {"feeds": [{"name": "Dead", "url": base + "/nope.xml"},
                                 {"name": "RSS", "url": base + "/rss.xml"}]}
            code, log, cands = collect(cfg_bad)
            expect("collect tolerates one failing source",
                   code == 0 and len(cands) >= 1 and "warn" in log, log)
            cfg_all_bad = {"feeds": [{"name": "Dead",
                                      "url": base + "/nope.xml"}]}
            code, log, cands = collect(cfg_all_bad)
            expect("collect exits 1 when all sources fail", code == 1, log)
    finally:
        server.shutdown()

    # notify: template rendering, no real send
    sys.path.insert(0, str(SCRIPTS))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "notify", SCRIPTS / "notify.py")
    notify = importlib.util.module_from_spec(spec); spec.loader.exec_module(notify)
    payload = notify.render(
        {"msg_type": "text", "content": {"text": "{text}"}}, "hello")
    expect("notify renders feishu template",
           payload == {"msg_type": "text", "content": {"text": "hello"}},
           str(payload))
    code, out = run("notify.py", "--dry-run")
    expect("notify --dry-run prints payload",
           code == 0 and "2026-01-06" in out, out)

    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
