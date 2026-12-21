"""Pull this week's candidate items from every source in sources.yml.

Writes data/raw/<date>.json: {date, fetched_at, items:[...], status:{source_id: "ok 5" | "error ..."}}.
One broken feed never breaks the issue: errors are recorded and skipped.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
import sys
import time

import feedparser
import requests

from .common import RAW_DIR, clean_text, issue_date, sources_config, write_json

UA = "DadNickWire/1.0 (+https://github.com; weekly family digest)"
TIMEOUT = 20


def _id(*parts: str) -> str:
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:10]


def _get(url: str, retries: int = 2) -> requests.Response:
    for attempt in range(retries + 1):
        r = requests.get(url, headers={"User-Agent": UA, "Accept": "*/*"}, timeout=TIMEOUT)
        if r.status_code in (429, 500, 502, 503, 504) and attempt < retries:
            time.sleep(3 * (attempt + 1))  # YouTube feeds 503 now and then
            continue
        r.raise_for_status()
        return r


def _ts(struct) -> dt.datetime | None:
    if not struct:
        return None
    return dt.datetime.fromtimestamp(time.mktime(struct), tz=dt.timezone.utc)


def fetch_rss(src: dict, url: str) -> list[dict]:
    feed = feedparser.parse(_get(url).content)
    if feed.bozo and not feed.entries:
        raise ValueError(f"unparseable feed: {feed.bozo_exception}")
    out = []
    for e in feed.entries:
        when = _ts(e.get("published_parsed") or e.get("updated_parsed"))
        image = None
        if e.get("media_thumbnail"):
            image = e.media_thumbnail[0].get("url")
        elif e.get("media_content"):
            image = next((m.get("url") for m in e.media_content if m.get("url")), None)
        summary = e.get("summary") or ""
        if not summary and e.get("content"):
            summary = e.content[0].get("value", "")
        if "media_description" in e:
            summary = summary or e.get("media_description", "")
        out.append(
            {
                "title": clean_text(e.get("title"), 200),
                "url": e.get("link"),
                "published": when.isoformat() if when else None,
                "summary": clean_text(summary),
                "image": image,
            }
        )
    return out


def fetch_mojang(src: dict, url: str) -> list[dict]:
    data = _get(url).json()
    out = []
    for e in data.get("entries", []):
        version = e.get("version", "")
        kind = e.get("type", "")
        img = (e.get("image") or {}).get("url")
        if img and img.startswith("/"):
            img = "https://launchercontent.mojang.com" + img
        out.append(
            {
                "title": e.get("title") or f"Minecraft {version}",
                "url": f"https://minecraft.wiki/w/Java_Edition_{version}",
                "published": e.get("date"),
                "summary": clean_text(e.get("shortText") or e.get("body") or ""),
                "image": img,
                "extra": {"version": version, "type": kind},
            }
        )
    return out


def fetch_steam(src: dict, url: str) -> list[dict]:
    data = _get(url).json()
    out = []
    for e in data.get("appnews", {}).get("newsitems", []):
        when = dt.datetime.fromtimestamp(e.get("date", 0), tz=dt.timezone.utc)
        out.append(
            {
                "title": clean_text(e.get("title"), 200),
                "url": e.get("url"),
                "published": when.isoformat(),
                "summary": clean_text(e.get("contents")),
                "image": None,
                "extra": {"feed": e.get("feedlabel")},
            }
        )
    return out


KINDS = {"rss": fetch_rss, "mojang": fetch_mojang, "steam": fetch_steam}


def _parse_when(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def fetch_all(date: str) -> dict:
    cfg = sources_config()
    now = dt.datetime.combine(dt.date.fromisoformat(date), dt.time(23, 59), tzinfo=dt.timezone.utc)
    items, status = [], {}
    for src in cfg["sources"]:
        fn = KINDS[src["kind"]]
        errors = []
        got = None
        for url in src["urls"]:
            try:
                got = fn(src, url)
                break
            except Exception as ex:  # noqa: BLE001 - one bad feed must not sink the issue
                errors.append(f"{url}: {type(ex).__name__}: {str(ex)[:160]}")
        if got is None:
            status[src["id"]] = "error " + " | ".join(errors)
            print(f"  ✗ {src['id']}: {errors[-1]}", file=sys.stderr)
            continue
        cutoff = now - dt.timedelta(days=src.get("lookback_days", 10))
        pat = re.compile(src["filter"]) if src.get("filter") else None
        kept = []
        for it in got:
            when = _parse_when(it.get("published"))
            if when and (when < cutoff or when > now + dt.timedelta(days=1)):
                continue
            if pat and not pat.search(f"{it['title']} {it['summary']}"):
                continue
            if not it.get("url") or not it.get("title"):
                continue
            it.update(
                id=_id(src["id"], it["url"]),
                section=src["section"],
                source=src["name"],
                source_id=src["id"],
            )
            kept.append(it)
        kept = kept[: src.get("max_items", 5)]
        items.extend(kept)
        status[src["id"]] = f"ok {len(kept)}/{len(got)}"
        print(f"  ✓ {src['id']}: {len(kept)} kept of {len(got)}")
    # The same story often arrives from two feeds (e.g. patch notes + Minecraft.net): keep the first.
    seen, unique = set(), []
    for it in items:
        key = re.sub(r"[^a-z0-9]", "", it["title"].lower())
        if key in seen:
            continue
        seen.add(key)
        unique.append(it)
    items = unique
    return {
        "date": date,
        "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "items": items,
        "status": status,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    a = ap.parse_args(argv)
    date = issue_date(a.date)
    print(f"Fetching feeds for {date}")
    raw = fetch_all(date)
    write_json(RAW_DIR / f"{date}.json", raw)
    print(f"Wrote {len(raw['items'])} candidates → data/raw/{date}.json")
    if not raw["items"]:
        sys.exit("No items fetched from any source")


if __name__ == "__main__":
    main()
