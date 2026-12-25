"""What the two readers told us: reactions, picks and tracks. Read-only, from the shared Supabase project.

Every function returns something empty when the network or the table isn't there, so Sunday never waits on it.
"""
from __future__ import annotations

import sys

import requests

from .common import site_config

WEIGHT = {"👍": 1, "🤯": 2, "🔥": 2}
NAMES = {"dad": "Dad", "nick": "Nick"}


def _select(query: str) -> list[dict]:
    cfg = site_config()
    base, key = cfg.get("supabase_url"), cfg.get("supabase_anon_key")
    if not base or not key:
        return []
    try:
        r = requests.get(f"{base}/rest/v1/{query}", headers={"apikey": key}, timeout=10)
        r.raise_for_status()
        rows = r.json()
        return rows if isinstance(rows, list) else []
    except (requests.RequestException, ValueError) as ex:
        print(f"(community data unavailable: {type(ex).__name__})", file=sys.stderr)
        return []


def reactions() -> list[dict]:
    return _select("wire_reactions?select=issue,item_id,emoji,who&order=id.desc&limit=1000")


def drops(week: str) -> list[dict]:
    if not site_config().get("drops"):
        return []
    return _select(f"wire_drops?week=eq.{week}&select=who,kind,title,url,note&order=created_at.asc")


def split_drops(rows: list[dict]) -> tuple[dict, dict]:
    """(picks, tracks): the latest pick per person, and up to 3 tracks each."""
    picks: dict = {}
    tracks: dict = {"dad": [], "nick": []}
    for r in rows:
        if r.get("who") not in NAMES or not str(r.get("url", "")).startswith("https://") or not r.get("title"):
            continue
        row = {"title": r["title"], "url": r["url"], "note": r.get("note") or ""}
        if r.get("kind") == "pick":
            picks[r["who"]] = row
        elif r.get("kind") == "track":
            tracks[r["who"]].append(row)
    return picks, {k: v[-3:] for k, v in tracks.items()}


def taste(rows: list[dict], issues: list[dict], recent: int = 4) -> dict:
    """Turn reactions on the last few issues into section limits the code enforces.

    favourite: the section they reacted to most (3+ points) may have 3 stories instead of 2.
    ignored:   sections shown at least twice with no reaction at all are held to 1. Only counted once
               they've reacted to something, otherwise a quiet week would punish everything.
    """
    issues = sorted(issues, key=lambda i: i["date"], reverse=True)[:recent]
    where = {(i["date"], it["id"]): it for i in issues for it in i["items"]}
    score: dict[str, int] = {}
    per_item: dict[str, dict] = {}
    for r in rows:
        it = where.get((r.get("issue"), r.get("item_id")))
        if not it or r.get("who") not in NAMES:
            continue
        pts = WEIGHT.get(r.get("emoji"), 0)
        score[it["section"]] = score.get(it["section"], 0) + pts
        e = per_item.setdefault(it["id"], {"item": it, "pts": 0, "who": set()})
        e["pts"] += pts
        e["who"].add(r["who"])
    if not score:
        return {}
    shown: dict[str, int] = {}
    for it in where.values():
        shown[it["section"]] = shown.get(it["section"], 0) + 1
    fav = max(score, key=lambda s: score[s])
    best = max((e for e in per_item.values() if e["item"]["section"] == fav), key=lambda e: (len(e["who"]), e["pts"]))
    return {
        "favourite": fav if score[fav] >= 3 else None,
        "because": best["item"]["title"],
        "who": sorted(best["who"]),
        "ignored": sorted(s for s, n in shown.items() if n >= 2 and s not in score),
        "liked": [e["item"]["title"] for e in sorted(per_item.values(), key=lambda e: -e["pts"])][:6],
    }


def limits(t: dict, default: int = 2) -> dict:
    lim = {s: 1 for s in t.get("ignored", [])}
    if t.get("favourite"):
        lim[t["favourite"]] = 3
    return {"default": default, **lim}


def promote(t: dict, items: list[dict]) -> list[dict]:
    """The best-liked section's top story goes straight after the lead."""
    i = next((n for n, it in enumerate(items) if n and it["section"] == t.get("favourite")), None)
    return items if i is None else [items[0], items[i], *items[1:i], *items[i + 1:]]


def feedback_line(t: dict, items: list[dict], sections: dict, steered: bool = True) -> str:
    """One line saying what the reactions changed. Only claims a change that is visible in this issue.
    steered=False means the stories were chosen by hand, so only the running order can be down to reactions."""
    if not t:
        return ""
    count: dict[str, int] = {}
    for it in items:
        count[it["section"]] = count.get(it["section"], 0) + 1
    label = lambda s: sections.get(s, {}).get("label", s)  # noqa: E731
    fav = t.get("favourite")
    if fav:
        who = "You both" if len(t["who"]) == 2 else NAMES[t["who"][0]]
        why = f"{who.replace('You', 'you')} reacted to “{t['because']}”."
        if steered and count.get(fav, 0) > 2:
            return f"Extra {label(fav)}: {why}"
        if len(items) > 1 and items[1]["section"] == fav:
            return f"{label(fav)} moved up: {why}"
    held = [s for s in t.get("ignored", []) if count.get(s, 0) <= 1]
    if steered and held:
        return f"Less {label(held[0])}: neither of you reacted to it lately."
    return ""
