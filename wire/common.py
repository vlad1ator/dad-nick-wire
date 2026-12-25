"""Shared helpers for the Dad & Nick Wire pipeline."""
from __future__ import annotations

import datetime as dt
import html
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW_DIR = DATA / "raw"
FULLTEXT_DIR = DATA / "fulltext"  # gitignored: other people's articles, for the curator only
ISSUES_DIR = DATA / "issues"
PACIFIC = ZoneInfo("America/Los_Angeles")


def load_yaml(path: Path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def sources_config():
    return load_yaml(ROOT / "wire" / "sources.yml")


def site_config():
    return load_yaml(ROOT / "site.yml")


def today_pacific() -> dt.date:
    return dt.datetime.now(PACIFIC).date()


def issue_date(arg: str | None = None) -> str:
    """The issue's date (YYYY-MM-DD, Pacific). Defaults to today."""
    if arg:
        return dt.date.fromisoformat(arg).isoformat()
    return today_pacific().isoformat()


_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


def clean_text(s: str | None, limit: int = 600) -> str:
    if not s:
        return ""
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = _TAG.sub(" ", s)
    s = html.unescape(s)
    s = re.sub(r"\[/?[a-z0-9]+[^\]]*\]", " ", s)  # Steam BBCode
    s = re.sub(r"\{STEAM_CLAN_IMAGE\}[\w/.-]*", " ", s)
    s = _WS.sub(" ", s).strip()
    if len(s) > limit:
        s = s[: limit - 1].rsplit(" ", 1)[0] + "…"
    return s


def read_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def all_issues() -> list[dict]:
    """Every published issue, newest first."""
    issues = [read_json(p) for p in sorted(ISSUES_DIR.glob("*.json"))]
    return sorted(issues, key=lambda i: i["date"], reverse=True)


def next_issue_no(date: str) -> int:
    existing = {i["date"]: i["issue_no"] for i in all_issues()}
    if date in existing:
        return existing[date]
    return max(existing.values(), default=0) + 1
