#!/usr/bin/env python3
"""发布后推送 / Post-publish notification.

把当日头条标题 + 站链接 POST 到一个 generic webhook。飞书 / 钉钉 /
Slack / Discord 都接受带 text 字段的 JSON，模板可配，默认同时带
text 与 content 两个字段，多数机器人开箱可用。

Post the day's headlines plus the site link to a generic webhook.
Feishu / DingTalk / Slack / Discord bots all accept a JSON body with a
text field; the template is configurable.

边界：只做 webhook。邮件与微信不做——前者要 SMTP 凭证与退订处理，
后者要企业微信/公众号资质，都超出模板范围；需要的人在 webhook
后面自己接转发。

配置（二选一，环境变量优先）：
  环境变量 VERIBRIEF_WEBHOOK_URL / VERIBRIEF_SITE_URL /
           VERIBRIEF_WEBHOOK_TEMPLATE（JSON 字符串，{text} 占位）
  或 notify.json（已 gitignore，见 notify.example.json）：
  {"webhook_url": "...", "site_url": "https://you.github.io/veribrief/",
   "template": {"msg_type": "text", "content": {"text": "{text}"}}}

模板示例：
  飞书  {"msg_type": "text", "content": {"text": "{text}"}}
  钉钉  {"msgtype": "text", "text": {"content": "{text}"}}
  Slack {"text": "{text}"}
  Discord {"content": "{text}"}

Usage: python3 scripts/notify.py [--date YYYY-MM-DD] [--lang zh|en]
       [--dry-run]   # 只打印将要发送的 JSON，不真发
发送失败 exit 1 并报明原因。纯标准库，零依赖。
"""
import argparse, json, os, sys
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEMPLATE = {"text": "{text}", "content": "{text}"}


def load_config():
    cfg = {}
    p = ROOT / "notify.json"
    if p.exists():
        cfg = json.loads(p.read_text(encoding="utf-8"))
    if os.environ.get("VERIBRIEF_WEBHOOK_URL"):
        cfg["webhook_url"] = os.environ["VERIBRIEF_WEBHOOK_URL"]
    if os.environ.get("VERIBRIEF_SITE_URL"):
        cfg["site_url"] = os.environ["VERIBRIEF_SITE_URL"]
    if os.environ.get("VERIBRIEF_WEBHOOK_TEMPLATE"):
        cfg["template"] = json.loads(os.environ["VERIBRIEF_WEBHOOK_TEMPLATE"])
    return cfg


def build_text(date, lang, site_url):
    suffix = "-en" if lang == "en" else ""
    issue = json.loads((ROOT / "data" / f"{date}{suffix}.json")
                       .read_text(encoding="utf-8"))
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    name = config.get("site_name", {}).get(lang, "VeriBrief")
    lines = [f"{name} · {date}"]
    headlines = issue.get("headlines") or []
    if headlines:
        lines += [f"- {h['title']}" for h in headlines]
    else:
        lines.append("(quiet day)" if lang == "en" else "（平静日，无头条）")
    if site_url:
        link = site_url.rstrip("/") + f"/#date={date}"
        if lang == "en":
            link += "&lang=en"
        lines.append(link)
    return "\n".join(lines)


def render(template, text):
    """把模板里所有 {text} 占位替换成正文，返回可 POST 的 dict。"""
    if isinstance(template, dict):
        return {k: render(v, text) for k, v in template.items()}
    if isinstance(template, list):
        return [render(v, text) for v in template]
    if isinstance(template, str):
        return template.replace("{text}", text)
    return template


def main():
    ap = argparse.ArgumentParser(
        description="Push headlines to a webhook / 头条推送到 webhook")
    ap.add_argument("--date", default=None, help="issue date (default: latest)")
    ap.add_argument("--lang", default="zh", choices=("zh", "en"))
    ap.add_argument("--dry-run", action="store_true",
                    help="print payload, do not send / 只打印不发送")
    args = ap.parse_args()

    cfg = load_config()
    date = args.date or json.loads(
        (ROOT / "data" / "index.json").read_text(encoding="utf-8"))["dates"][0]
    try:
        text = build_text(date, args.lang, cfg.get("site_url", ""))
    except FileNotFoundError as e:
        print(f"error: issue not found: {e.filename}", file=sys.stderr)
        return 1
    payload = render(cfg.get("template") or DEFAULT_TEMPLATE, text)

    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    url = cfg.get("webhook_url")
    if not url:
        print("error: no webhook configured — set VERIBRIEF_WEBHOOK_URL "
              "or copy notify.example.json to notify.json", file=sys.stderr)
        return 1
    req = Request(url, data=json.dumps(payload).encode("utf-8"),
                  headers={"Content-Type": "application/json",
                           "User-Agent": "VeriBrief-notify/1.0"})
    try:
        with urlopen(req, timeout=15) as r:
            status = r.status
    except Exception as e:
        print(f"error: webhook POST failed: {e}", file=sys.stderr)
        return 1
    if status >= 300:
        print(f"error: webhook returned HTTP {status}", file=sys.stderr)
        return 1
    print(f"notified {date} headlines via webhook (HTTP {status})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
