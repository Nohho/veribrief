#!/usr/bin/env python3
"""可选采集层 / Optional collection layer.

从你关注的来源自动收录候选条目到 candidates.json，供人工或 agent
挑选、核实后写进当日简报。采集只负责「收录候选」，不做核实：
heat 打分、引用原文、过门禁的纪律与不用采集层时完全一致。

Collect candidates from sources you follow into candidates.json, for a
human or agent to pick from, verify, and write into the day's issue.
Collection only gathers candidates; it verifies nothing.

来源类型 / Source types (sources.json, see sources.example.json):
  feeds            RSS 2.0 / Atom 订阅源
  pages            普通网页（取 title / meta description / 正文前段）
  hackernews       Hacker News 官方 Firebase API（top/new/best）
  github_releases  GitHub 公开 API 的仓库 releases（无 token）

顶层 keywords.include / keywords.exclude 做声明式关键词过滤
（标题+摘要）：include 非空时命中才收，exclude 命中剔除。

Usage:
  cp sources.example.json sources.json   # 填你的关注源（不进仓）
  python3 scripts/collect.py [--sources sources.json] [--out candidates.json]
                             [--days 30] [--since-hours 72]

去重：URL 规范化后互斥，并剔除近 --days 天往期简报中已出现的 URL。
单源失败只告警继续；全部源失败 exit 1。纯标准库，零依赖。
"""
import argparse, json, re, sys
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
UA = "VeriBrief-collect/1.0 (+https://github.com/Nohho/veribrief)"
TIMEOUT = 15


def fetch(url, accept="*/*"):
    req = Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urlopen(req, timeout=TIMEOUT) as r:
        return r.read(), r.headers.get_content_charset() or "utf-8"


def fetch_json(url):
    raw, charset = fetch(url, "application/json")
    return json.loads(raw.decode(charset, "replace"))


def strip_html(text, limit=500):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def parse_date(value):
    """RSS 的 RFC822 与 Atom/ISO 两种日期都收，返回 aware datetime 或 None。"""
    if not value:
        return None
    value = value.strip()
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(value)
        except (TypeError, ValueError):
            return None
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def child_text(elem, names):
    for child in elem:
        if local(child.tag) in names and child.text and child.text.strip():
            return child.text.strip()
    return ""


def parse_feed(raw):
    """解析 RSS 2.0 或 Atom，返回条目 dict 列表（不含 source/fetched_at）。"""
    root = ET.fromstring(raw)
    items = []
    for elem in root.iter():
        kind = local(elem.tag)
        if kind not in ("item", "entry"):
            continue
        title = child_text(elem, ("title",))
        link = child_text(elem, ("link",))
        if not link:  # Atom 的 link 在 href 属性里
            for child in elem:
                if local(child.tag) == "link" and child.get("href"):
                    if child.get("rel") in (None, "alternate"):
                        link = child.get("href")
                        break
                    link = link or child.get("href")
        summary = child_text(elem, ("description", "summary", "content"))
        published = parse_date(child_text(
            elem, ("pubDate", "published", "updated", "date")))
        if title and link:
            items.append({"title": strip_html(title, 300), "url": link,
                          "summary": strip_html(summary),
                          "published": published})
    return items


class PageParser(HTMLParser):
    """容忍失败的网页提取：title、meta description、正文前几段。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.description, self.paras = "", "", []
        self._in_title = self._in_p = self._skip = False
        self._buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title, self._buf = True, []
        elif tag == "meta" and not self.description:
            if a.get("name") == "description" or \
               a.get("property") == "og:description":
                self.description = (a.get("content") or "").strip()
        elif tag in ("script", "style", "nav", "footer", "header"):
            self._skip = True
        elif tag == "p" and not self._skip:
            self._in_p, self._buf = True, []

    def handle_endtag(self, tag):
        if tag == "title" and self._in_title:
            self.title = " ".join("".join(self._buf).split())
            self._in_title = False
        elif tag in ("script", "style", "nav", "footer", "header"):
            self._skip = False
        elif tag == "p" and self._in_p:
            text = " ".join("".join(self._buf).split())
            if len(text) >= 40:
                self.paras.append(text)
            self._in_p = False

    def handle_data(self, data):
        if self._in_title or self._in_p:
            self._buf.append(data)


def parse_page(raw, charset, url):
    parser = PageParser()
    try:
        parser.feed(raw.decode(charset, "replace"))
    except Exception:
        pass  # 容忍失败：拿到多少算多少
    summary = parser.description or " ".join(parser.paras[:3])
    return [{"title": strip_html(parser.title, 300) or url, "url": url,
             "summary": strip_html(summary), "published": None}]


def collect_feed(src):
    raw, _ = fetch(src["url"],
                   "application/rss+xml, application/atom+xml, */*")
    return parse_feed(raw)


def collect_page(src):
    raw, charset = fetch(src["url"], "text/html")
    return parse_page(raw, charset, src["url"])


def collect_hackernews(src):
    kind = src.get("kind", "top")
    if kind not in ("top", "new", "best"):
        raise ValueError(f"hackernews kind must be top/new/best, got {kind!r}")
    base = src.get("api_base", "https://hacker-news.firebaseio.com/v0")
    ids = fetch_json(f"{base}/{kind}stories.json")[:int(src.get("limit", 30))]
    items = []
    for item_id in ids:
        try:
            it = fetch_json(f"{base}/item/{item_id}.json")
        except Exception as e:
            print(f"warn: hackernews item {item_id}: {e}", file=sys.stderr)
            continue
        if not it or not it.get("title"):
            continue
        url = it.get("url") or \
            f"https://news.ycombinator.com/item?id={item_id}"
        published = None
        if it.get("time"):
            published = datetime.fromtimestamp(it["time"], timezone.utc)
        items.append({"title": strip_html(it["title"], 300), "url": url,
                      "summary": f"HN score {it.get('score', 0)}",
                      "published": published, "score": it.get("score")})
    return items


def collect_github_releases(src):
    repo = src["repo"]
    base = src.get("api_base", "https://api.github.com")
    limit = int(src.get("limit", 3))
    releases = fetch_json(f"{base}/repos/{repo}/releases?per_page={limit}")
    items = []
    for rel in releases:
        if rel.get("draft"):
            continue
        name = rel.get("name") or rel.get("tag_name") or ""
        items.append({
            "title": f"{repo} {name}".strip(),
            "url": rel.get("html_url", ""),
            "summary": strip_html(rel.get("body") or ""),
            "published": parse_date(rel.get("published_at")),
        })
    return [i for i in items if i["url"]]


COLLECTORS = {"feeds": collect_feed, "pages": collect_page,
              "hackernews": collect_hackernews,
              "github_releases": collect_github_releases}


def normalize_url(url):
    p = urlparse(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query)
                       if not k.lower().startswith("utm_")])
    path = p.path.rstrip("/") or "/"
    return urlunparse((p.scheme.lower(), p.netloc.lower(), path, "", query, ""))


def past_urls(days):
    """近 days 天往期简报里已出现过的 URL（规范化后）。"""
    seen, cutoff = set(), datetime.now(timezone.utc).date() - timedelta(days=days)
    for p in (ROOT / "data").glob("*.json"):
        if p.name == "index.json":
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            issue = datetime.fromisoformat(d["date"]).date()
        except Exception:
            continue
        if issue < cutoff:
            continue
        for url in re.findall(r'"url"\s*:\s*"([^"]+)"',
                              p.read_text(encoding="utf-8")):
            seen.add(normalize_url(url))
    return seen


def keyword_ok(item, keywords):
    text = f"{item['title']} {item.get('summary', '')}".lower()
    include = [k.lower() for k in keywords.get("include") or []]
    exclude = [k.lower() for k in keywords.get("exclude") or []]
    if include and not any(k in text for k in include):
        return False
    return not any(k in text for k in exclude)


def main():
    ap = argparse.ArgumentParser(
        description="Collect candidates from followed sources / "
                    "从关注源收录候选条目")
    ap.add_argument("--sources", default=str(ROOT / "sources.json"),
                    help="sources config (default: sources.json)")
    ap.add_argument("--out", default=str(ROOT / "candidates.json"),
                    help="output file (default: candidates.json)")
    ap.add_argument("--days", type=int, default=30,
                    help="dedupe against past issues within N days "
                         "(default 30) / 与近 N 天往期去重")
    ap.add_argument("--since-hours", type=float, default=None,
                    help="only items newer than N hours; undated items "
                         "are kept and flagged / 只收最近 N 小时，"
                         "无日期条目保留并标注")
    args = ap.parse_args()

    try:
        config = json.loads(Path(args.sources).read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"error: {args.sources} not found — "
              "cp sources.example.json sources.json first", file=sys.stderr)
        return 1
    keywords = config.get("keywords") or {}
    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cutoff = None
    if args.since_hours is not None:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=args.since_hours)

    candidates, seen, ok_sources, total_sources = [], past_urls(args.days), 0, 0
    for kind, collector in COLLECTORS.items():
        for src in config.get(kind) or []:
            total_sources += 1
            name = src.get("name") or src.get("url") or src.get("repo") or kind
            try:
                items = collector(src)
            except Exception as e:
                print(f"warn: source '{name}' ({kind}) failed: {e}",
                      file=sys.stderr)
                continue
            ok_sources += 1
            kept = 0
            for item in items:
                if not keyword_ok(item, keywords):
                    continue
                published = item.get("published")
                if cutoff and published and published < cutoff:
                    continue
                key = normalize_url(item["url"])
                if key in seen:
                    continue
                seen.add(key)
                entry = {"title": item["title"], "url": item["url"],
                         "source": name,
                         "published": published.date().isoformat()
                         if published else None,
                         "summary": item.get("summary", ""),
                         "fetched_at": fetched_at}
                if published is None:
                    entry["undated"] = True
                if item.get("score") is not None:
                    entry["score"] = item["score"]
                candidates.append(entry)
                kept += 1
            print(f"{name}: {len(items)} fetched, {kept} kept")

    if total_sources and ok_sources == 0:
        print("error: all sources failed / 全部源失败", file=sys.stderr)
        return 1
    out = {"generated_at": fetched_at, "count": len(candidates),
           "candidates": candidates}
    Path(args.out).write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"wrote {len(candidates)} candidates to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
