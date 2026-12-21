"""A fake Anthropic client for tests and local dev. Costs nothing, needs no network.

Usage: WIRE_MOCK_CLAUDE=1 python -m wire.run --date 2026-12-20
"""
from __future__ import annotations

import json
from types import SimpleNamespace


class _Messages:
    def __init__(self, raw: dict, calls: list):
        self._raw = raw
        self._calls = calls

    def create(self, **kwargs):
        self._calls.append(kwargs)
        picks = self._raw["items"][:8]
        body = {
            "headline": "Mock issue: the robots are rehearsing",
            "intro": "This is canned output from the mock client. No API credits were harmed.",
            "items": [
                {"id": c["id"], "title": c["title"][:60], "blurb": f"Mock blurb for {c['source']}.", "ask": "Why, though?"}
                for c in picks
            ],
            "challenge": {
                "title": "Mock Challenge",
                "kind": "web toy",
                "tagline": "Placeholder challenge from the mock client.",
                "setup": "Two laptops, one call.",
                "dad": "Dad part.",
                "nick": "Nick part.",
                "steps": ["one", "two", "three", "four"],
                "win": "It works.",
                "bonus": "It works twice.",
                "inspired_by": picks[0]["id"] if picks else None,
            },
            "music": {"notes_for_dad": "Mock notes for Dad.", "notes_for_nick": "Mock notes for Nick.", "guest": []},
        }
        return SimpleNamespace(
            content=[SimpleNamespace(type="tool_use", name="publish_issue", input=json.loads(json.dumps(body)))],
            stop_reason="tool_use",
            usage=SimpleNamespace(input_tokens=0, output_tokens=0),
        )


class MockClient:
    is_mock = True

    def __init__(self, raw: dict):
        self.calls: list = []
        self.messages = _Messages(raw, self.calls)
