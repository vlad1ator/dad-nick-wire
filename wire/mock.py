"""A fake Anthropic client for tests and local dev. Costs nothing, needs no network.

Usage: WIRE_MOCK_CLAUDE=1 python -m wire.curate --date 2026-12-20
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
        first, *picks = self._raw["items"][:8]
        body = {
            "headline": "Mock issue: the robots are rehearsing",
            "lead": {"id": first["id"], "short": "Mock lead", "story": ["Canned output from the mock client.", "No API credits were harmed."], "ask": "Why, though?", "toy": "wobble"},
            "items": [
                {"id": c["id"], "title": c["title"][:60], "short": "Mock", "blurb": f"Mock blurb for {c['source']}."}
                for c in picks
            ],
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
