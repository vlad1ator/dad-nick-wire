"""Offline tests. No network, no API credits: every Claude call is mocked."""
import json
from types import SimpleNamespace

import pytest

from wire import build, curate, fetch
from wire.mock import MockClient

RAW = {
    "date": "2026-12-20",
    "status": {"a": "ok 3/3"},
    "items": [
        {"id": f"id{i}", "section": sec, "source": "Test", "source_id": "t", "title": f"Item {i}",
         "summary": f"Summary {i}", "url": f"https://example.com/{i}", "published": "2026-12-18T10:00:00+00:00", "image": None}
        for i, sec in enumerate(["science", "minecraft", "lerobot", "first", "satisfactory", "vibecode", "science", "first", "minecraft"])
    ],
}


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / "2026-12-20.json").write_text(json.dumps(RAW))
    monkeypatch.setattr(curate, "RAW_DIR", raw_dir)
    monkeypatch.setattr(curate, "all_issues", lambda: [])
    monkeypatch.setattr(curate, "next_issue_no", lambda d: 1)
    monkeypatch.setattr(curate, "current_music", lambda d: {"week": d, "dad": [], "nick": []})
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("WIRE_MOCK_CLAUDE", raising=False)

    def no_real_client(*a, **k):
        raise AssertionError("tests must never build a real Anthropic client")

    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", no_real_client)
    return tmp_path


def test_parse_json_handles_fences_and_chatter():
    assert curate.parse_json('Sure!\n```json\n{"a": 1}\n```') == {"a": 1}


def test_mock_client_one_call_and_schema(sandbox):
    client = MockClient(RAW)
    issue = curate.curate("2026-12-20", client=client)
    assert len(client.calls) == 1, "exactly one model call per issue"
    call = client.calls[0]
    assert call["model"] == "claude-haiku-5-5" and call["max_tokens"] <= 3000
    assert call["tool_choice"] == {"type": "tool", "name": "publish_issue"}
    assert issue["curated_by"] == "mock"
    assert 3 <= len(issue["items"]) <= 9
    assert issue["challenge"]["title"]
    for it in issue["items"]:
        assert it["url"].startswith("https://") and it["section"] in issue["sections"]


def test_hallucinated_ids_are_dropped(sandbox):
    ed = {"items": [{"id": "id0", "blurb": "x"}, {"id": "nope", "blurb": "y"}, {"id": "id1"}, {"id": "id2"}], "challenge": {}, "music": {}}
    issue = curate.assemble(RAW, {"week": "2026-12-20", "dad": [], "nick": []}, ed, "test")
    assert [i["id"] for i in issue["items"]] == ["id0", "id1", "id2"]


def test_no_key_uses_fallback(sandbox):
    issue = curate.curate("2026-12-20")
    assert issue["curated_by"] == "fallback"
    assert len(issue["items"]) == 8
    assert {i["section"] for i in issue["items"]} >= {"science", "minecraft", "lerobot", "first", "satisfactory", "vibecode"}
    assert len(issue["music"]["guest"]) == 3


def test_broken_model_output_falls_back(sandbox):
    bad = SimpleNamespace(messages=SimpleNamespace(create=lambda **k: SimpleNamespace(content=[SimpleNamespace(text="not json")], usage=None)))
    assert curate.curate("2026-12-20", client=bad)["curated_by"] == "fallback"


def test_liner_notes_only_for_people_who_picked(sandbox, monkeypatch):
    monkeypatch.setattr(curate, "current_music", lambda d: {"week": d, "dad": [{"title": "So What", "artist": "Miles Davis"}], "nick": []})
    issue = curate.curate("2026-12-20", client=MockClient(RAW))
    assert issue["music"]["notes_for_nick"] and not issue["music"]["notes_for_dad"] and not issue["music"]["guest"]


def test_fetch_rss_parsing(monkeypatch):
    atom = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">
    <entry><title>A Pump With No Moving Parts</title><link href="https://youtu.be/x"/><published>2026-12-10T00:00:00Z</published>
    <media:group><media:thumbnail url="https://i.ytimg.com/x.jpg"/><media:description>Knudsen &lt;b&gt;pump&lt;/b&gt;</media:description></media:group></entry></feed>"""
    monkeypatch.setattr(fetch, "_get", lambda url: SimpleNamespace(content=atom))
    [item] = fetch.fetch_rss({}, "https://x")
    assert item["title"] == "A Pump With No Moving Parts"
    assert item["image"] == "https://i.ytimg.com/x.jpg"
    assert item["published"].startswith("2026-12-10")


def test_build_renders_site(sandbox, monkeypatch):
    issue = curate.curate("2026-12-20", client=MockClient(RAW))
    out = sandbox / "_site"
    monkeypatch.setattr(build, "OUT", out)
    monkeypatch.setattr(build, "all_issues", lambda: [issue])
    assert build.build() == 1
    html = (out / "index.html").read_text()
    assert "THE <span class=\"d\">DAD</span>" in html and "Mock Challenge" in html and 'data-emoji="🤯"' in html
    assert (out / "issues/2026-12-20/index.html").exists() and (out / "archive/index.html").exists()
    assert "<rss" in (out / "feed.xml").read_text()
    assert "window.WIRE = {\"supabaseUrl\"" in html, "inline config must be raw JSON, not HTML-escaped"
    assert 'name="robots" content="noindex' in html and (out / "robots.txt").exists()


def test_empty_wire_model_env_uses_default(sandbox, monkeypatch):
    monkeypatch.setenv("WIRE_MODEL", "")  # GitHub passes unset repo variables as ""
    client = MockClient(RAW)
    curate.curate("2026-12-20", client=client)
    assert client.calls[0]["model"] == "claude-haiku-5-5"
