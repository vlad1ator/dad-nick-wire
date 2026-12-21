"""Turn raw candidates into an issue: Claude picks ~8 items, writes blurbs,
invents one 30-minute remote build challenge, and writes music liner notes.

Modes
  * ANTHROPIC_API_KEY set  -> real Claude call (model from WIRE_MODEL, default claude-haiku-5-5)
  * WIRE_MOCK_CLAUDE=1     -> canned fake response (tests / local dev, costs nothing)
  * no key                 -> deterministic fallback curator, so the weekly issue never fails

Writes data/issues/<date>.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

from .common import ISSUES_DIR, RAW_DIR, ROOT, all_issues, issue_date, load_yaml, next_issue_no, read_json, sources_config, write_json
from .fallback import fallback_curation

DEFAULT_MODEL = "claude-haiku-5-5"
MAX_TOKENS = int(os.environ.get("WIRE_MAX_TOKENS", "3000"))

# Who the readers are. The public default stays generic on purpose (this repo is public).
# For a richer persona, set the WIRE_ABOUT repo secret; it is sent to Claude but never published.
DEFAULT_ABOUT = (
    "The readers are a dad and his teenage son who live on opposite coasts. "
    "The son is into Minecraft, Satisfactory, building PCs and servers, FIRST robotics, robot arms and vibecoding; "
    "the dad is a tech founder who loves physics."
)

SYSTEM_TEMPLATE = """You are the editor of "The Dad & Nick Wire", a weekly feed shared by a father and son.
{about}
The vibe is Veritasium: shared curiosity, "wait, WHY does that happen?". It is NOT homework, NOT a lesson and NOT a parent being cool.

Voice rules for every word you write:
- Punchy, specific, a little dry. Talk like a smart older friend, not a teacher or a brand.
- No cringe: no "epic", "lit", "fam", "no cap", "level up your skills", no emoji spam, no exclamation-mark pileups.
- Lead with the surprising fact or the question, not "In this video...".
- Never invent facts that aren't in the item text. If the item is thin, say less.
Return ONLY valid JSON, no prose around it."""


def system_prompt() -> str:
    return SYSTEM_TEMPLATE.format(about=os.environ.get("WIRE_ABOUT") or DEFAULT_ABOUT)

PROMPT = """Today is {date}. Here are this week's candidate items (JSON lines). Each has id, section, source, title, summary.

{candidates}

Past challenge titles (don't repeat these ideas): {past}

Music swap this week (from music.yml):
{music}

Produce JSON with exactly these keys:
{{
  "headline": "issue headline, max 8 words, intriguing",
  "intro": "2 sentences max setting up this week's theme",
  "items": [  // pick the best 8 (7-9 ok). Cover as many sections as possible; at least one science pick and one vibecode tool if available. Skip boring admin posts (volunteer registration, hotel info) unless big.
    {{"id": "<candidate id>", "title": "rewritten title, max 9 words", "blurb": "2-3 sentences: what it is + why it's interesting", "ask": "one curiosity question you two could argue about over a call"}}
  ],
  "challenge": {{
    "title": "short catchy name",
    "kind": "web toy | redstone | robot arm | server | physics",
    "tagline": "one line",
    "setup": "what each person needs open (they are on video call, different coasts, each on own computer)",
    "dad": "Dad's part",
    "nick": "Nick's part",
    "steps": ["4-6 concrete steps that fit in 30 minutes"],
    "win": "how you know you're done / who wins",
    "bonus": "optional stretch goal",
    "inspired_by": "<candidate id this riffs on, or null>"
  }},
  "music": {{
    "notes_for_dad": "playful liner notes (2-3 sentences) about NICK's picks, written to Dad. Empty string if Nick picked nothing.",
    "notes_for_nick": "playful liner notes (2-3 sentences) about DAD's picks, written to Nick. Empty string if Dad picked nothing.",
    "guest": [  // ONLY if both lists are empty: 3 real, well-known tracks a physics-loving dad and a Minecraft/robotics teen could both like, else []
      {{"title": "...", "artist": "...", "note": "one-line liner note"}}
    ]
  }}
}}"""


def current_music(date: str) -> dict:
    """The music.yml week entry for this issue (latest week <= date)."""
    data = load_yaml(ROOT / "music.yml")
    weeks = sorted(data.get("weeks") or [], key=lambda w: str(w.get("week")))
    chosen = None
    for w in weeks:
        if str(w.get("week")) <= date:
            chosen = w
    chosen = chosen or {}
    return {
        "week": str(chosen.get("week", date)),
        "dad": [t for t in (chosen.get("dad") or []) if t and t.get("title")][:3],
        "nick": [t for t in (chosen.get("nick") or []) if t and t.get("title")][:3],
    }


def build_prompt(raw: dict, music: dict) -> str:
    lines = [
        json.dumps(
            {"id": c["id"], "section": c["section"], "source": c["source"], "title": c["title"], "summary": c["summary"][:350]},
            ensure_ascii=False,
        )
        for c in raw["items"]
    ]
    past = [i.get("challenge", {}).get("title") for i in all_issues()][:12]

    def fmt(ts):
        return "; ".join(f"{t['title']} — {t.get('artist','?')}" for t in ts) or "(nothing yet)"

    music_txt = f"Dad picked: {fmt(music['dad'])}\nNick picked: {fmt(music['nick'])}"
    return PROMPT.format(date=raw["date"], candidates="\n".join(lines), past=json.dumps(past), music=music_txt)


def parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("no JSON object in model output")
    return json.loads(text[start : end + 1])


def call_claude(prompt: str, client=None, model: str | None = None) -> dict:
    """One Claude call. `client` is injectable so tests never touch the network."""
    if client is None:
        import anthropic

        client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    model = model or os.environ.get("WIRE_MODEL") or DEFAULT_MODEL  # unset repo vars arrive as ""
    msg = client.messages.create(
        model=model,
        max_tokens=MAX_TOKENS,
        system=system_prompt(),
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(getattr(b, "text", "") for b in msg.content)
    out = parse_json(text)
    out["_model"] = model
    usage = getattr(msg, "usage", None)
    if usage is not None:
        out["_usage"] = {"input_tokens": getattr(usage, "input_tokens", None), "output_tokens": getattr(usage, "output_tokens", None)}
    return out


def assemble(raw: dict, music: dict, ed: dict, curated_by: str) -> dict:
    """Merge the editor's picks with the raw item data into the issue schema."""
    cfg = sources_config()
    by_id = {c["id"]: c for c in raw["items"]}
    items = []
    for pick in ed.get("items", []):
        c = by_id.get(pick.get("id"))
        if not c:
            continue  # model hallucinated an id: drop it
        items.append(
            {
                "id": c["id"],
                "section": pick.get("section") if pick.get("section") in cfg["sections"] else c["section"],
                "title": pick.get("title") or c["title"],
                "original_title": c["title"],
                "url": c["url"],
                "source": c["source"],
                "published": c.get("published"),
                "image": c.get("image"),
                "blurb": pick.get("blurb", ""),
                "ask": pick.get("ask", ""),
            }
        )
    if len(items) < 3:
        raise ValueError(f"editor returned only {len(items)} valid items")
    m = ed.get("music", {}) or {}
    issue_music = {
        "week": music["week"],
        "dad": music["dad"],
        "nick": music["nick"],
        "notes_for_nick": m.get("notes_for_nick", "") if music["dad"] else "",
        "notes_for_dad": m.get("notes_for_dad", "") if music["nick"] else "",
        "guest": (m.get("guest") or [])[:3] if not (music["dad"] or music["nick"]) else [],
    }
    return {
        "issue_no": next_issue_no(raw["date"]),
        "date": raw["date"],
        "headline": ed.get("headline", "This week on the Wire"),
        "intro": ed.get("intro", ""),
        "items": items,
        "challenge": ed.get("challenge", {}),
        "music": issue_music,
        "sections": cfg["sections"],
        "curated_by": curated_by,
        "model": ed.get("_model"),
        "usage": ed.get("_usage"),
        "sources_status": raw.get("status", {}),
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }


def curate(date: str, client=None, editor_json: str | None = None, label: str = "hand") -> dict:
    raw = read_json(RAW_DIR / f"{date}.json")
    music = current_music(date)
    if editor_json:  # a hand- (or chat-) written editor file, same shape as the model's JSON
        return assemble(raw, music, read_json(Path(editor_json)), label)
    if os.environ.get("WIRE_MOCK_CLAUDE") == "1" and client is None:
        from .mock import MockClient

        client = MockClient(raw)
    if client is not None or os.environ.get("ANTHROPIC_API_KEY"):
        try:
            ed = call_claude(build_prompt(raw, music), client=client)
            label = "mock" if client is not None and getattr(client, "is_mock", False) else "claude-api"
            return assemble(raw, music, ed, label)
        except Exception as ex:  # noqa: BLE001 - never lose the issue over one bad call
            print(f"Claude curation failed ({type(ex).__name__}: {ex}); using fallback", file=sys.stderr)
    else:
        print("ANTHROPIC_API_KEY not set; using fallback curator", file=sys.stderr)
    return assemble(raw, music, fallback_curation(raw, music, past=all_issues()), "fallback")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--editor-json", help="skip the API: use this editor JSON (same shape the model returns)")
    ap.add_argument("--label", default="hand", help="curated_by label when using --editor-json")
    a = ap.parse_args(argv)
    date = issue_date(a.date)
    issue = curate(date, editor_json=a.editor_json, label=a.label)
    write_json(ISSUES_DIR / f"{date}.json", issue)
    print(f"Issue #{issue['issue_no']} ({issue['curated_by']}): {issue['headline']} — {len(issue['items'])} items")


if __name__ == "__main__":
    main()
