"""No-API curator: deterministic picks. (The challenge comes from challenges.yml either way.)

Used when ANTHROPIC_API_KEY is missing or a Claude call fails, so Sunday's
issue always ships. Blurbs are the feed's own words, trimmed. The workflow then
marks its run as failed, after publishing, so GitHub tells the owner.
"""
from __future__ import annotations

import re

SECTION_ORDER = ["science", "builds", "hardware", "minecraft", "lerobot", "first", "satisfactory", "vibecode"]

BORING = ("volunteer", "hotel", "registration", "preferencing", "advancement", "housing", "survey", "webinar", "sale", "discount", "% off",
          "release candidate", "hotfix", "advisors", " review")

_JUNK = re.compile(r"\bThe post .{5,200} (?:appeared|first appeared) .*|\bThe post [A-Z][^.]*$|Article URL:.*|Comments URL:.*|Points: \d+.*|https?://\S+|\s*…?\s*read more\s*$", re.I | re.S)


def tidy(text: str, limit: int = 260) -> str:
    """Whole sentences up to the limit, without the link boilerplate some feeds put in their summary."""
    text = re.sub(r"\s+", " ", _JUNK.sub("", text or "")).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(p) for p in (". ", "! ", "? "))
    return cut[: end + 1] if end > 60 else cut.rsplit(" ", 1)[0] + "…"


def fallback_curation(raw: dict, music: dict, n: int = 8) -> dict:
    by_section: dict[str, list[dict]] = {}
    dull: list[dict] = []
    for c in raw["items"]:
        if any(b in c["title"].lower() for b in BORING):
            dull.append(c)
            continue
        by_section.setdefault(c["section"], []).append(c)
    for lst in by_section.values():  # a picture and something to say come first, then the newest
        lst.sort(key=lambda c: (bool(c.get("image")), len(tidy(c["summary"])) > 60, c.get("published") or ""), reverse=True)
    picks: list[dict] = []
    while len(picks) < n and any(by_section.values()):
        for sec in SECTION_ORDER:
            if by_section.get(sec) and len(picks) < n:
                picks.append(by_section[sec].pop(0))
    picks += dull[: max(0, 6 - len(picks))]  # a thin week: better dull than empty
    clean = lambda t: re.sub(r"^Show HN: ", "", t)  # noqa: E731
    return {
        "headline": clean(picks[0]["title"]) if picks else "Fresh off the wire",
        "intro": "Straight off the feeds this week: the AI editor didn't show up.",
        "items": [
            {"id": c["id"], "title": clean(c["title"]), "blurb": tidy(c["summary"]) or f"New from {c['source']}.", "ask": ""}
            for c in picks
        ],
        "music": {"notes_for_dad": "", "notes_for_nick": ""},
    }
