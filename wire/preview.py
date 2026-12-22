"""Build a private look at an issue that isn't published: _preview/index.html.

  python -m wire.preview                    the pinned issue, exactly as it will ship
  python -m wire.preview --sample           the same, plus made-up picks, tracks and reactions
Reads data/pinned/ (or --editor-json), never writes to data/issues/, never calls the API or the database.
"""
from __future__ import annotations

import argparse

from . import build, curate
from .common import ROOT, read_json


def make(date: str, editor_json: str | None = None, sample: bool = False) -> dict:
    s = read_json(ROOT / "data" / "preview" / "sample.json") if sample else {}
    return curate.curate(date, editor_json=editor_json, label="Claude, in chat (preview)", drops=s.get("drops", []), reactions=s.get("reactions", []))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-27")
    ap.add_argument("--editor-json")
    ap.add_argument("--sample", action="store_true", help="add invented picks, tracks and reactions")
    a = ap.parse_args(argv)
    path = a.editor_json or str(curate.PINNED_DIR / f"{a.date}.json")
    issue = make(a.date, path, a.sample)
    build.OUT = ROOT / "_preview"
    # no Supabase in a preview: reactions stay on the device, so trying things out can't touch the live table
    build.build(extra=[issue], overrides={"supabase_url": "", "supabase_anon_key": "", "drops": False, "show_drop": True})
    print(f"Preview of #{issue['issue_no']} “{issue['headline']}”: python -m http.server -d _preview 8000  → http://localhost:8000")


if __name__ == "__main__":
    main()
