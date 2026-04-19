"""
Trigger the IT Resolution Pipeline via GitHub repository_dispatch.

Sends a 'new-incident' event to GitHub Actions, which starts the
run-pipeline.yml workflow. Use this to test the webhook trigger
locally before wiring up ServiceNow.

Usage:
    python scripts/trigger_pipeline.py
    python scripts/trigger_pipeline.py --ticket INC0000042
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
import os

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPO = os.getenv("GITHUB_REPO", "")  # e.g. "roeeash/AutoflowIT"

GITHUB_API = "https://api.github.com"


# ---------------------------------------------------------------------------
# Trigger
# ---------------------------------------------------------------------------


def trigger_dispatch(ticket: str | None = None) -> int:
    """Send a repository_dispatch event to GitHub. Returns 0 on success."""
    if not GITHUB_TOKEN:
        print("ERROR: GITHUB_TOKEN is not set in .env")
        print("       Create a PAT at https://github.com/settings/tokens")
        print("       with 'repo' scope and add it to your .env file.")
        return 1

    if not GITHUB_REPO:
        print("ERROR: GITHUB_REPO is not set in .env")
        print("       Add GITHUB_REPO=owner/repo to your .env file.")
        return 1

    url = f"{GITHUB_API}/repos/{GITHUB_REPO}/dispatches"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
    }

    payload: dict = {"event_type": "new-incident"}
    if ticket:
        payload["client_payload"] = {"ticket": ticket}

    print(f"Triggering repository_dispatch on {GITHUB_REPO} ...")
    print(f"  event_type: new-incident")
    if ticket:
        print(f"  ticket:     {ticket}")

    resp = requests.post(url, headers=headers, json=payload, timeout=30)

    if resp.status_code == 204:
        print(f"\nSuccess! Workflow dispatched.")
        print(f"Check: https://github.com/{GITHUB_REPO}/actions")
        return 0

    print(f"\nFailed — HTTP {resp.status_code}")
    try:
        print(json.dumps(resp.json(), indent=2))
    except Exception:
        print(resp.text)
    return 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Trigger the IT Resolution Pipeline via GitHub webhook"
    )
    parser.add_argument(
        "--ticket",
        default=None,
        help="Optional ticket number to include in the payload (e.g. INC0000042)",
    )
    args = parser.parse_args()
    sys.exit(trigger_dispatch(args.ticket))


if __name__ == "__main__":
    main()
