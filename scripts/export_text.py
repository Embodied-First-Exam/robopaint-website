#!/usr/bin/env python3
"""Write robots.txt, sitemap.xml, llms.txt and llms-full.txt at the site root from index.html and assets/data.

    python3 scripts/export_text.py        (run after any change to index.html or assets/data; then commit the four files)

Exits non-zero if index.html carries noindex or lacks a title, description or canonical link: every page stays
open to every reader, finished or not.
"""
from __future__ import annotations

import html as H
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://" + (ROOT / "CNAME").read_text(encoding="utf-8").strip()
EFE = "https://www.embodied-first-exam.ai/"
AGENTS = ["*", "Googlebot", "Bingbot", "Applebot", "Applebot-Extended", "Google-Extended", "GPTBot", "OAI-SearchBot",
          "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "CCBot",
          "Meta-ExternalAgent", "Meta-ExternalFetcher", "Amazonbot", "DuckAssistBot", "MistralAI-User", "Bytespider"]


def day() -> str:
    d = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%cs"], capture_output=True, text=True).stdout.strip()
    return d or date.today().isoformat()


def page_text(s: str) -> str:
    s = s.split("<body", 1)[-1]
    s = re.sub(r"<(script|style|svg|nav|template)\b[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<!--.*?-->", " ", s, flags=re.S)
    for n in range(1, 4):
        s = re.sub(rf"<h{n}\b[^>]*>(.*?)</h{n}>", lambda x, n=n: f"\n\n{'#' * (n + 1)} {x.group(1)}\n\n", s, flags=re.S)
    s = re.sub(r"<(br|/p|/li|/div|/section|/figure)\b[^>]*>", "\n", s, flags=re.I)
    s = H.unescape(re.sub(r"<[^>]+>", " ", s))
    out = []
    for ln in s.splitlines():
        ln = re.sub(r"\s+", " ", ln).strip()
        if ln and (not out or out[-1] != ln):
            out.append(ln)
    return "\n\n".join(out)


def main() -> int:
    idx = (ROOT / "index.html").read_text(encoding="utf-8")
    bad = []
    if re.search(r'<meta[^>]+name="robots"[^>]+content="[^"]*(noindex|none)', idx, re.I):
        bad.append("index.html: noindex")
    title = H.unescape((re.search(r"<title>(.*?)</title>", idx, re.S) or [None, ""])[1]).strip()
    desc = H.unescape((re.search(r'<meta name="description" content="([^"]*)"', idx) or [None, ""])[1])
    for what, ok in (("title", title), ("description", desc), ("canonical", 'rel="canonical"' in idx)):
        if not ok:
            bad.append(f"index.html: no {what}")
    if bad:
        print("closed to outside readers:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1

    works = json.loads((ROOT / "assets/data/works.json").read_text(encoding="utf-8"))["works"]
    res = json.loads((ROOT / "assets/data/results.json").read_text(encoding="utf-8"))
    (ROOT / "robots.txt").write_text("".join(f"User-agent: {a}\nAllow: /\n\n" for a in AGENTS)
                                     + f"Sitemap: {ORIGIN}/sitemap.xml\n", encoding="utf-8")
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      f"  <url><loc>{ORIGIN}/</loc><lastmod>{day()}</lastmod></url>\n</urlset>\n", encoding="utf-8")
    head = f"# RoboPaint\n\n> {desc}\n\nSite: {ORIGIN}/\nPart of the Embodied First Exam: {EFE}\n"
    (ROOT / "llms.txt").write_text(head + f"\n## Pages\n\n- [{title}]({ORIGIN}/): {desc}\n- [Every work and result as plain text]({ORIGIN}/llms-full.txt)\n",
                                   encoding="utf-8")
    lines = [head, "\n## The page\n\n" + page_text(idx), f"\n\n## The {len(works)} works\n"]
    for w in works:
        med = {"calligraphy": "calligraphy", "pointed_pen": "pointed-pen lettering"}.get(w.get("medium"),
                                                                                   f"{w.get('family')} painting")
        bits = [med, w.get("script") or "", f"difficulty {w.get('difficulty')}", f"{w.get('strokes')} strokes"]
        name = w.get("title") or w["id"]
        extra = " · ".join(b for b in bits if b)
        rd = f" ({w['reading']}: {w['gloss']})" if w.get("reading") and w.get("gloss") else ""
        lines.append(f"- {name}{rd}: {extra}. {ORIGIN}/?work={w['id']}\n")
    lines.append(f"\n## Results\n\nSource: {res.get('source', '')}. A point is a work solved: the picture matches and the hand passes.\n\n"
                 "| Agent | Harness | Open book | Closed book |\n|---|---|---|---|\n")
    for r in res["runs"]:
        o, c = r["summary"]["open"], r["summary"]["closed"]
        lines.append(f"| {r['model']} | {r['harness']} | {o['solved']} of {o['of']} | {c['solved']} of {c['of']} |\n")
    (ROOT / "llms-full.txt").write_text("".join(lines), encoding="utf-8")
    print("wrote robots.txt, sitemap.xml, llms.txt, llms-full.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
