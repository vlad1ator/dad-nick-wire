"""Offline tests. No network, no API credits: every Claude call is mocked."""
import json
from types import SimpleNamespace

import pytest

from wire import build, community, curate, fetch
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
    monkeypatch.setattr(curate, "PINNED_DIR", tmp_path / "pinned")
    monkeypatch.setattr(curate, "FULLTEXT_DIR", tmp_path / "fulltext")
    monkeypatch.setattr(community, "reactions", lambda: [])
    monkeypatch.setattr(community, "drops", lambda week: [])
    monkeypatch.delenv("WIRE_MODEL", raising=False)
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
    assert call["model"] == "claude-haiku-5-5" and call["max_tokens"] <= 10000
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


def test_broken_model_output_falls_back(sandbox):
    bad = SimpleNamespace(messages=SimpleNamespace(create=lambda **k: SimpleNamespace(content=[SimpleNamespace(text="not json")], usage=None)))
    assert curate.curate("2026-12-20", client=bad)["curated_by"] == "fallback"


def test_liner_notes_only_for_people_who_picked(sandbox, monkeypatch):
    monkeypatch.setattr(curate, "current_music", lambda d: {"week": d, "dad": [{"title": "So What", "artist": "Miles Davis"}], "nick": []})
    issue = curate.curate("2026-12-20", client=MockClient(RAW))
    assert issue["music"]["notes_for_nick"] and not issue["music"]["notes_for_dad"]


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
    assert '<span class="d">DAD</span>' in html and issue["challenge"]["title"] in html and "Mock lead" in html and 'data-emoji="🤯"' in html
    assert (out / "play/brownout/index.html").exists() and (out / "drop/index.html").exists()
    assert (out / "issues/2026-12-20/index.html").exists() and (out / "archive/index.html").exists()
    assert "<rss" in (out / "feed.xml").read_text()
    assert "window.WIRE = {\"supabaseUrl\"" in html, "inline config must be raw JSON, not HTML-escaped"
    assert 'name="robots" content="noindex' in html and (out / "robots.txt").exists()


def test_empty_wire_model_env_uses_default(sandbox, monkeypatch):
    monkeypatch.setenv("WIRE_MODEL", "")  # GitHub passes unset repo variables as ""
    client = MockClient(RAW)
    curate.curate("2026-12-20", client=client)
    assert client.calls[0]["model"] == "claude-haiku-5-5"


def item(i, section="science", **kw):
    return {**RAW["items"][0], "id": i, "section": section, "title": i, "url": f"https://example.com/{i}", **kw}


def test_stronger_models_are_not_forced_and_fall_back_to_haiku(sandbox, monkeypatch):
    """Sonnet/Opus 5.5+ answer a forced tool_choice with a 400. If the chosen model fails, Haiku gets one try."""
    calls = []
    good = MockClient(RAW)

    def create(**k):
        calls.append((k["model"], k["tool_choice"]["type"]))
        if "haiku" not in k["model"]:
            raise RuntimeError("400")
        return good.messages.create(**k)

    monkeypatch.setenv("WIRE_MODEL", "claude-sonnet-5-6")
    issue = curate.curate("2026-12-20", client=SimpleNamespace(messages=SimpleNamespace(create=create)))
    assert calls == [("claude-sonnet-5-6", "auto"), ("claude-haiku-5-5", "tool")]
    assert issue["curated_by"] == "claude-api" and issue["items"][0]["story"]


def test_meta_talk_is_scrubbed():
    assert curate.scrub("It uses 21 watts. The summary doesn't say more.") == "It uses 21 watts."
    assert curate.scrub("The post office robot is real. It sorts mail.") == "The post office robot is real. It sorts mail."
    assert curate.scrub("The source doesn't name the answer in the summary.") == ""


def test_prompt_uses_full_text(sandbox):
    (sandbox / "fulltext").mkdir()
    (sandbox / "fulltext" / "2026-12-20.json").write_text(json.dumps({"id0": "the buried detail"}))
    client = MockClient(RAW)
    curate.curate("2026-12-20", client=client)
    assert "the buried detail" in client.calls[0]["messages"][0]["content"]


def test_pictured_stories_win_when_there_are_enough():
    secs = ["science", "minecraft", "lerobot", "first", "satisfactory", "vibecode"]
    raw = {"date": "2026-12-20", "status": {}, "items": [item(f"p{i}", s, image="https://x/y.jpg") for i, s in enumerate(secs)] + [item("bare", "hardware")]}
    ed = {"items": [{"id": c["id"], "title": c["id"], "blurb": "x"} for c in raw["items"]], "music": {}}
    out = curate.assemble(raw, {"week": "2026-12-20", "dad": [], "nick": []}, ed, "t")
    assert all(i["image"] for i in out["items"]) and len(out["items"]) == 6


def test_pinned_issue_ships_without_an_api_call(sandbox, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "would-spend-money")  # the sandbox makes building a client an error
    (sandbox / "pinned").mkdir()
    ed = {"headline": "Pinned", "lead": {"id": "z0", "story": ["One.", "Two."]}, "raw_items": [item(f"z{i}", s) for i, s in enumerate(["first", "science", "builds"])],
          "items": [{"id": "z1", "blurb": "x"}, {"id": "z2", "blurb": "y"}], "music": {}}
    (sandbox / "pinned" / "2026-12-20.json").write_text(json.dumps(ed))
    issue = curate.curate("2026-12-20")
    assert issue["headline"] == "Pinned" and [i["id"] for i in issue["items"]] == ["z0", "z1", "z2"]


def test_the_real_pinned_issue_is_complete():
    path = curate.PINNED_DIR / "2026-12-29.json"
    if not path.exists():
        pytest.skip("no pinned issue")
    ed = json.loads(path.read_text())
    issue = curate.assemble({"date": "2026-12-29", "items": ed["raw_items"]}, {"week": "2026-12-29", "dad": [], "nick": []}, ed, "t")
    assert len(issue["items"]) == 8 and all(i["image"] and i["short"] for i in issue["items"])
    assert issue["items"][0]["toy"]["id"] == "wobble"
    assert not any(curate._META_TALK.search(i["blurb"]) for i in issue["items"])


def test_challenges_are_tested_dad_safe_and_rotate():
    bank = curate.load_yaml(curate.ROOT / "wire" / "challenges.yml")
    for c in bank:
        assert c["tested"] and c["minutes"] <= 30 and c["dad"] and c["nick"] and c["win"]
        assert (curate.ROOT / "templates" / f"play_{c['play']}.html").exists()
        assert "minecraft" not in (c["dad"] + c["nick"] + c["tagline"]).lower()
    first = curate.pick_challenge("2026-12-27", [])
    then = curate.pick_challenge("2027-01-03", [{"date": "2026-12-27", "challenge": first}])
    assert first["id"] == "brownout" and then["id"] != first["id"]


def test_reactions_change_the_mix():
    past = {"date": "2026-12-20", "items": [{"id": "a", "section": "builds", "title": "Clock"}, {"id": "b", "section": "first", "title": "B"}, {"id": "c", "section": "first", "title": "C"}]}
    rows = [{"issue": "2026-12-20", "item_id": "a", "emoji": "🔥", "who": "nick"}, {"issue": "2026-12-20", "item_id": "a", "emoji": "🤯", "who": "dad"}]
    t = community.taste(rows, [past])
    assert community.limits(t) == {"default": 2, "builds": 3, "first": 1}
    secs = {"builds": {"label": "Builds"}, "first": {"label": "FIRST"}}
    assert community.feedback_line(t, [{"section": "builds"}] * 3, secs) == "Extra Builds: you both reacted to “Clock”."
    assert "Extra" not in community.feedback_line(t, [{"section": "builds"}], secs), "never claim a change that isn't there"
    order = community.promote(t, [{"section": "science"}, {"section": "first"}, {"section": "builds"}])
    assert [i["section"] for i in order] == ["science", "builds", "first"]
    assert community.feedback_line(t, order, secs, steered=False) == "Builds moved up: you both reacted to “Clock”."
    assert community.feedback_line(t, [{"section": "science"}], secs, steered=False) == "", "a hand-picked issue wasn't cut by reactions"
    assert community.taste([], [past]) == {} and community.feedback_line({}, [], secs) == ""


def test_drops_become_picks_and_tracks():
    row = lambda **k: {"who": "nick", "kind": "pick", "title": "T", "url": "https://a.com", "note": "", **k}  # noqa: E731
    picks, tracks = community.split_drops([row(title="old"), row(title="new"), row(who="dad", kind="track"), row(url="javascript:alert(1)", title="evil"), row(who="mallory")])
    assert picks == {"nick": {"title": "new", "url": "https://a.com", "note": ""}} and len(tracks["dad"]) == 1


def test_supabase_down_is_not_fatal(monkeypatch):
    def boom(*a, **k):
        raise community.requests.ConnectionError("down")
    monkeypatch.setattr(community.requests, "get", boom)
    assert community.reactions() == []


def test_past_stories_are_not_run_again(sandbox, monkeypatch):
    past = {"date": "2026-12-13", "issue_no": 1, "items": [{"id": "id0", "section": "science", "title": "x"}]}
    monkeypatch.setattr(curate, "all_issues", lambda: [past])
    issue = curate.curate("2026-12-20")
    assert issue["curated_by"] == "fallback" and "id0" not in [i["id"] for i in issue["items"]]
    assert len(curate.unseen(RAW, [{"items": [{"id": f"id{i}"} for i in range(5)]}])["items"]) == 9, "a thin week keeps them all"


def test_the_pinned_issue_only_repeats_its_lead():
    path = curate.PINNED_DIR / "2026-12-29.json"
    if not path.exists():
        pytest.skip("no pinned issue")
    ed = json.loads(path.read_text())
    ran = {i["id"] for d in ("2026-12-20", "2026-12-27") for i in json.loads((curate.ROOT / f"data/issues/{d}.json").read_text())["items"]}
    assert not ran & {i["id"] for i in ed["items"]}


def test_fallback_blurbs_are_readable():
    from wire.fallback import tidy
    assert tidy("Article URL: https://a.b/c Comments URL: https://n.y/z Points: 250 # Comments: 89") == ""
    assert tidy("A real sentence. The post A Real Title appeared first on Some Site.") == "A real sentence."
    assert tidy("Some festive music and even …read more") == "Some festive music and even"
    assert tidy("A first sentence that is long enough to stand on its own feet. " + "word " * 80).endswith("own feet.")


def test_hostile_feed_values_stay_inert(sandbox, monkeypatch):
    evil = "https://i.ytimg.com/vi/abc/hqdefault.jpg?';document.title='PWNED';//"
    raw = {**RAW, "items": [item("a", image=evil), item("bad", "builds", image=None) | {"url": "javascript:alert(1)"}, *[item(f"b{i}", s) for i, s in enumerate(["first", "minecraft", "lerobot"])]]}
    ed = {"items": [{"id": c["id"], "title": c["id"], "blurb": "x"} for c in raw["items"]], "music": {}}
    issue = curate.assemble(raw, {"week": "2026-12-20", "dad": [], "nick": []}, ed, "t")
    assert "bad" not in [i["id"] for i in issue["items"]]
    monkeypatch.setattr(build, "OUT", sandbox / "_site")
    monkeypatch.setattr(build, "all_issues", lambda: [issue])
    build.build()
    html = (sandbox / "_site" / "index.html").read_text()
    import re
    assert "PWNED" in html and not any("PWNED" in h for h in re.findall(r'onerror="[^"]*"', html))


def test_preview_replaces_the_published_issue_of_the_same_date(sandbox, monkeypatch):
    issue = curate.curate("2026-12-20", client=MockClient(RAW))
    monkeypatch.setattr(build, "OUT", sandbox / "_site")
    monkeypatch.setattr(build, "all_issues", lambda: [issue])
    assert build.build(extra=[{**issue, "headline": "Newer copy"}]) == 1


def test_tapes_load_the_player_only_when_there_is_a_tape(sandbox, monkeypatch):
    issue = curate.curate("2026-12-20", client=MockClient(RAW))
    monkeypatch.setattr(build, "OUT", sandbox / "_site")
    monkeypatch.setattr(build, "all_issues", lambda: [json.loads(json.dumps(issue))])
    build.build(overrides={"drops": False})
    assert "static/tape.js" not in (sandbox / "_site/index.html").read_text()
    issue["music"]["nick"] = [{"title": "Sweden", "url": "https://youtu.be/8GW6sLrK40k"}]
    build.build(overrides={"drops": False})
    html = (sandbox / "_site/index.html").read_text()
    assert "static/tape.js" in html and "<iframe" not in html, "no player until someone taps"
