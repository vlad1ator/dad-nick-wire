"""Render data/issues/*.json into the static site in _site/.

_site/index.html                 latest issue
_site/issues/<date>/index.html   every issue (permalinks)
_site/archive/index.html         issue archive
_site/feed.xml                   RSS of the Wire itself
_site/static/*                   css/js
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
from email.utils import format_datetime
from urllib.parse import quote_plus
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .common import ROOT, all_issues, site_config

OUT = ROOT / "_site"


def _env() -> Environment:
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))
    env.filters["nicedate"] = lambda s: dt.date.fromisoformat(s).strftime("%b %-d, %Y")
    env.filters["shortdate"] = lambda s: dt.date.fromisoformat(s).strftime("%b %-d")
    env.filters["q"] = quote_plus
    # JSON for an inline <script>: must NOT be HTML-escaped; "</" is neutralised instead
    env.filters["tojson_safe"] = lambda o: Markup(json.dumps(o, ensure_ascii=False).replace("</", "<\\/"))
    return env


def track_links(t: dict) -> dict:
    """Search links work without any Spotify/YouTube API (V1). An explicit url wins."""
    q = f"{t.get('title','')} {t.get('artist','')}".strip()
    return {
        **t,
        "spotify": f"https://open.spotify.com/search/{quote_plus(q)}",
        "youtube": f"https://www.youtube.com/results?search_query={quote_plus(q)}",
    }


YT = re.compile(r"https://i\d?\.ytimg\.com/vi/([\w-]+)/\w+\.jpg")


def prepare(issue: dict) -> dict:
    for it in issue["items"]:
        m = YT.match(it.get("image") or "")
        if m:  # feed thumbnails are letterboxed 4:3; maxres is clean 16:9 (falls back if missing)
            it["image_fallback"] = it["image"]
            it["image"] = f"https://i.ytimg.com/vi/{m.group(1)}/maxresdefault.jpg"
    m = issue.get("music", {})
    for k in ("dad", "nick", "guest"):
        m[k] = [track_links(t) for t in m.get(k, [])]
    ch = issue.get("challenge") or {}
    if ch.get("inspired_by"):
        ch["inspired_item"] = next((i for i in issue["items"] if i["id"] == ch["inspired_by"]), None)
    return issue


def write_feed(issues: list[dict], cfg: dict) -> str:
    base = cfg.get("base_url", "").rstrip("/")
    items = []
    for i in issues[:20]:
        link = f"{base}/issues/{i['date']}/"
        when = dt.datetime.combine(dt.date.fromisoformat(i["date"]), dt.time(9), tzinfo=dt.timezone.utc)
        desc = escape(i.get("intro", "")) + "".join(f"<br>• {escape(it['title'])}" for it in i["items"])
        items.append(
            f"<item><title>{escape(f'#{i['issue_no']}: ' + i['headline'])}</title><link>{link}</link>"
            f"<guid>{link}</guid><pubDate>{format_datetime(when)}</pubDate><description>{escape(desc)}</description></item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>{escape(cfg.get('title','The Dad & Nick Wire'))}</title><link>{base}/</link>"
        f"<description>{escape(cfg.get('tagline',''))}</description>{''.join(items)}</channel></rss>"
    )


def build() -> int:
    cfg = site_config()
    issues = [prepare(i) for i in all_issues()]
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "static").mkdir(parents=True)
    shutil.copytree(ROOT / "static", OUT / "static", dirs_exist_ok=True)
    env = _env()
    reactions_cfg = {
        "supabaseUrl": cfg.get("supabase_url") or "",
        "supabaseKey": cfg.get("supabase_anon_key") or "",
    }
    common = {"site": cfg, "issues": issues, "reactions_cfg": reactions_cfg}
    issue_tpl = env.get_template("issue.html")
    for n, issue in enumerate(issues):
        nav = {
            "newer": issues[n - 1] if n > 0 else None,
            "older": issues[n + 1] if n + 1 < len(issues) else None,
        }
        page = issue_tpl.render(issue=issue, root="../../", nav=nav, is_latest=(n == 0), **common)
        d = OUT / "issues" / issue["date"]
        d.mkdir(parents=True)
        (d / "index.html").write_text(page, encoding="utf-8")
        if n == 0:
            (OUT / "index.html").write_text(
                issue_tpl.render(issue=issue, root="", nav=nav, is_latest=True, **common), encoding="utf-8"
            )
    (OUT / "archive").mkdir()
    (OUT / "archive" / "index.html").write_text(env.get_template("archive.html").render(root="../", **common), encoding="utf-8")
    if not issues:
        (OUT / "index.html").write_text(env.get_template("archive.html").render(root="", **common), encoding="utf-8")
    (OUT / "feed.xml").write_text(write_feed(issues, cfg), encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    # Family site: ask search engines and AI crawlers not to index it (pages also carry a noindex meta tag)
    (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    print(f"Built {len(issues)} issue(s) → _site/")
    return len(issues)


if __name__ == "__main__":
    build()
