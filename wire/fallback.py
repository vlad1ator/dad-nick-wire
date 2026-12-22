"""No-API curator: deterministic picks. (The challenge comes from challenges.yml either way.)

Used when ANTHROPIC_API_KEY is missing or a Claude call fails, so Sunday's
issue always ships. Blurbs are the feed's own summary, trimmed.
"""
from __future__ import annotations

SECTION_ORDER = ["science", "builds", "hardware", "minecraft", "lerobot", "first", "satisfactory", "vibecode"]

BORING = ("volunteer", "hotel", "registration", "preferencing", "advancement", "housing", "survey", "webinar", "sale", "discount", "% off")

def fallback_curation(raw: dict, music: dict, n: int = 8) -> dict:
    by_section: dict[str, list[dict]] = {}
    for c in raw["items"]:
        if any(b in c["title"].lower() for b in BORING):
            continue
        by_section.setdefault(c["section"], []).append(c)
    for lst in by_section.values():
        lst.sort(key=lambda c: (bool(c.get("image")), c.get("published") or ""), reverse=True)
    picks: list[dict] = []
    while len(picks) < n and any(by_section.values()):
        for sec in SECTION_ORDER:
            if by_section.get(sec) and len(picks) < n:
                picks.append(by_section[sec].pop(0))
    guest = []
    if not (music["dad"] or music["nick"]):
        guest = [
            {"title": "Sweden", "artist": "C418", "note": "The Minecraft title theme. It's ambient and patient, like a world that hasn't spawned anything yet."},
            {"title": "The Robots", "artist": "Kraftwerk", "note": "1978. Germans in red shirts predicted your robot arm."},
            {"title": "Harder, Better, Faster, Stronger", "artist": "Daft Punk", "note": "Basically a changelog you can dance to."},
        ]
    return {
        "headline": "Fresh off the wire",
        "intro": "Straight off the feeds this week: the AI editor didn't show up.",
        "items": [
            {"id": c["id"], "title": c["title"], "blurb": (c["summary"][:260] or c["title"]), "ask": ""}
            for c in picks
        ],
        "music": {"notes_for_dad": "", "notes_for_nick": "", "guest": guest},
    }
