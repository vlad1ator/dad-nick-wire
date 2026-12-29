"""Optional: email the issue via Resend. Does nothing unless RESEND_API_KEY and WIRE_EMAIL_TO are set.

Env:
  RESEND_API_KEY   secret
  WIRE_EMAIL_TO    comma-separated recipients (secret, so addresses stay out of the repo)
  WIRE_EMAIL_FROM  optional, default "The Wire <onboarding@resend.dev>" (Resend's test sender;
                   it can only deliver to your own Resend account email until you verify a domain)
"""
from __future__ import annotations

import argparse
import os
import sys

import requests
from jinja2 import Environment, FileSystemLoader, select_autoescape

from .common import ISSUES_DIR, ROOT, issue_date, read_json, site_config


def render(issue: dict) -> str:
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))
    return env.get_template("email.html").render(issue=issue, site=site_config())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--dry-run", action="store_true", help="print the HTML instead of sending")
    a = ap.parse_args(argv)
    issue = read_json(ISSUES_DIR / f"{issue_date(a.date)}.json")
    html = render(issue)
    if a.dry_run:
        print(html)
        return
    key, to = os.environ.get("RESEND_API_KEY"), os.environ.get("WIRE_EMAIL_TO")
    if not key or not to:
        print("RESEND_API_KEY / WIRE_EMAIL_TO not set; skipping email")
        return
    r = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "from": os.environ.get("WIRE_EMAIL_FROM") or "The Wire <onboarding@resend.dev>",
            "to": [x.strip() for x in to.split(",") if x.strip()],
            "subject": f"{'[backup issue] ' if issue['curated_by'] == 'fallback' else ''}📡 Wire #{issue['issue_no']}: {issue['headline']}",
            "html": html,
        },
        timeout=20,
    )
    if r.status_code >= 300:
        print(f"Resend error {r.status_code}: {r.text[:300]}", file=sys.stderr)
        sys.exit(0)  # never fail the run over email
    print(f"Emailed issue #{issue['issue_no']}")


if __name__ == "__main__":
    main()
