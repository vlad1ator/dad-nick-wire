"""Render data/issues/*.json into the static site in _site/.

_site/index.html                 latest issue
_site/issues/<date>/index.html   every issue (permalinks)
_site/archive/index.html         issue archive
_site/play/<id>/index.html       two-player challenges
_site/drop/index.html            phone form for picks and tracks
_site/feed.xml                   RSS of the Wire itself
_site/static/*                   css/js
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import shutil
from email.utils import format_datetime
from urllib.parse import quote_plus
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .common import ROOT, all_issues, load_yaml, site_config, today_pacific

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
        m = YT.fullmatch(it.get("image") or "")
        if m:  # feed thumbnails are letterboxed 4:3; maxres is clean 16:9 (falls back if missing)
            it["image_fallback"] = it["image"]
            it["image"] = f"https://i.ytimg.com/vi/{m.group(1)}/maxresdefault.jpg"
    m = issue.get("music", {})
    for k in ("dad", "nick"):
        m[k] = [track_links(t) for t in m.get(k, [])]
    ch = issue.get("challenge") or {}
    if ch.get("inspired_by"):
        ch["inspired_item"] = next((i for i in issue["items"] if i["id"] == ch["inspired_by"]), None)
    return issue


def asset_version() -> str:
    """Changes whenever css/js changes, so phones don't mix a new page with last week's cached script."""
    h = hashlib.sha1()
    for p in sorted((ROOT / "static").rglob("*")):
        if p.suffix in (".css", ".js"):
            h.update(p.read_bytes())
    return h.hexdigest()[:8]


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


def build(extra: list[dict] | None = None, overrides: dict | None = None) -> int:
    """extra / overrides are for wire.preview only: issues and settings that aren't published."""
    cfg = {**site_config(), **(overrides or {})}
    by_date = {i["date"]: i for i in all_issues() + (extra or [])}  # a preview replaces the published issue of that date
    issues = [prepare(by_date[d]) for d in sorted(by_date, reverse=True)]
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "static").mkdir(parents=True)
    shutil.copytree(ROOT / "static", OUT / "static", dirs_exist_ok=True)
    env = _env()
    client_cfg = {
        "supabaseUrl": cfg.get("supabase_url") or "",
        "supabaseKey": cfg.get("supabase_anon_key") or "",
        "drops": bool(cfg.get("drops")),
    }
    common = {"site": cfg, "issues": issues, "client_cfg": client_cfg, "asset_v": asset_version()}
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
    latest = issues[0]["date"] if issues else today_pacific().isoformat()
    for c in load_yaml(ROOT / "wire" / "challenges.yml") or []:
        if c.get("play"):
            d = OUT / "play" / c["play"]
            d.mkdir(parents=True)
            (d / "index.html").write_text(env.get_template(f"play_{c['play']}.html").render(root="../../", date=latest, **common), encoding="utf-8")
    (OUT / "drop").mkdir()
    (OUT / "drop" / "index.html").write_text(env.get_template("drop.html").render(root="../", **common), encoding="utf-8")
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
