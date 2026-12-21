"""No-API curator: deterministic picks + a rotating challenge bank.

Used when ANTHROPIC_API_KEY is missing or a Claude call fails, so Sunday's
issue always ships. Blurbs are the feed's own summary, trimmed.
"""
from __future__ import annotations

import datetime as dt

SECTION_ORDER = ["science", "minecraft", "lerobot", "first", "satisfactory", "vibecode"]

BORING = ("volunteer", "hotel", "registration", "housing", "survey", "webinar", "sale", "discount", "% off")

CHALLENGES = [
    {
        "title": "Gravity Button",
        "kind": "web toy",
        "tagline": "One HTML file. One button. It falls when you hover.",
        "setup": "Video call + screen share. Each of you opens a blank file in any editor, or a blank CodePen.",
        "dad": "Write the physics: y += v; v += g each frame. Bounce when it hits the floor.",
        "nick": "Make it look good and make it run away from the cursor before it falls.",
        "steps": [
            "5 min: agree on the 'feel' (floaty moon or heavy brick?)",
            "10 min: Dad gets a box bouncing with requestAnimationFrame",
            "10 min: Nick adds the hover-dodge and the style",
            "5 min: merge into one file and swap gravity values live on the call",
        ],
        "win": "The button is catchable, but only barely. Each of you gets one try to click it.",
        "bonus": "Add a 'g' slider and find the value that feels like Mars (3.7 m/s²).",
    },
    {
        "title": "Redstone Coin Flip",
        "kind": "redstone",
        "tagline": "Build a fair random 50/50 in vanilla Minecraft.",
        "setup": "Both in the same world (Nick's server or a LAN/Realm), or each in a creative world.",
        "dad": "Argue about what 'fair' means and come up with a test: 20 flips, then count.",
        "nick": "Build the randomizer (dropper with 1 item + 1 junk item, or a hopper-clock trick).",
        "steps": [
            "5 min: each sketches one randomizer idea in chat",
            "15 min: build both, side by side",
            "5 min: 20 flips each, tally heads/tails",
            "5 min: decide whose is 'more random' and why",
        ],
        "win": "Closest to 10/10 after 20 flips. (Then talk about why exactly 10/10 is actually suspicious.)",
        "bonus": "Make it a 1-in-6 dice with a lamp display.",
    },
    {
        "title": "Arm Signature",
        "kind": "robot arm",
        "tagline": "Teach the SO-ARM101 to 'sign' a letter in the air.",
        "setup": "Whoever has the arm runs it, and the other directs over video. Leader–follower teleop or a scripted pose list.",
        "dad": "Pick the letter and write the 4–6 waypoints as joint angles on paper.",
        "nick": "Drive the arm through them and record it, smoothing out anything jerky.",
        "steps": [
            "5 min: choose a letter both of you can recognize from a webcam",
            "10 min: find each waypoint by hand-guiding or teleop",
            "10 min: replay it, tune the timing",
            "5 min: the remote person guesses the letter without being told",
        ],
        "win": "The remote person reads the letter on the first replay.",
        "bonus": "Do your initials as a two-letter 'autograph'.",
    },
    {
        "title": "Satisfactory Ratio Duel",
        "kind": "physics",
        "tagline": "Who designs the tightest factory on paper, with zero overflow?",
        "setup": "Pen and paper or a shared doc, plus the Satisfactory wiki for recipes.",
        "dad": "Solve it with math (rates, least common multiples).",
        "nick": "Solve it from game experience, then check against Dad's math.",
        "steps": [
            "2 min: pick a target, e.g. 10 reinforced iron plates/min",
            "15 min: each designs the machine counts, no talking",
            "8 min: compare and find any mismatch",
            "5 min: decide whose layout you'd actually build",
        ],
        "win": "Fewest machines with no belt backing up.",
        "bonus": "Add a power budget and see who needs fewer MW.",
    },
]


def _week_index(date: str) -> int:
    return dt.date.fromisoformat(date).isocalendar()[1]


def fallback_curation(raw: dict, music: dict, past: list[dict] | None = None, n: int = 8) -> dict:
    by_section: dict[str, list[dict]] = {}
    for c in raw["items"]:
        if any(b in c["title"].lower() for b in BORING):
            continue
        by_section.setdefault(c["section"], []).append(c)
    for lst in by_section.values():
        lst.sort(key=lambda c: c.get("published") or "", reverse=True)
    picks: list[dict] = []
    while len(picks) < n and any(by_section.values()):
        for sec in SECTION_ORDER:
            if by_section.get(sec) and len(picks) < n:
                picks.append(by_section[sec].pop(0))
    past_titles = {i.get("challenge", {}).get("title") for i in (past or [])}
    bank = [c for c in CHALLENGES if c["title"] not in past_titles] or CHALLENGES
    challenge = dict(bank[_week_index(raw["date"]) % len(bank)], inspired_by=None)
    guest = []
    if not (music["dad"] or music["nick"]):
        guest = [
            {"title": "Sweden", "artist": "C418", "note": "The Minecraft title theme. It's ambient and patient, like a world that hasn't spawned anything yet."},
            {"title": "The Robots", "artist": "Kraftwerk", "note": "1978. Germans in red shirts predicted your robot arm."},
            {"title": "Harder, Better, Faster, Stronger", "artist": "Daft Punk", "note": "Basically a changelog you can dance to."},
        ]
    return {
        "headline": "Fresh off the wire",
        "intro": "This week's picks from the feeds (auto-curated: the AI editor was offline).",
        "items": [
            {"id": c["id"], "title": c["title"], "blurb": (c["summary"][:260] or c["title"]), "ask": ""}
            for c in picks
        ],
        "challenge": challenge,
        "music": {"notes_for_dad": "", "notes_for_nick": "", "guest": guest},
    }
