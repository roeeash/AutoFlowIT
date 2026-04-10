"""
Extract a ServiceNow incident and related data via REST API.

Usage:
    python scripts/extract_ticket.py --all
    python scripts/extract_ticket.py --recent-day
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

load_dotenv()

INSTANCE_URL = os.getenv("SERVICENOW_INSTANCE_URL", "").rstrip("/")
USERNAME = os.getenv("SERVICENOW_USERNAME", "")
PASSWORD = os.getenv("SERVICENOW_PASSWORD", "")

if not all([INSTANCE_URL, USERNAME, PASSWORD]):
    print("ERROR: SERVICENOW_INSTANCE_URL, SERVICENOW_USERNAME, and "
          "SERVICENOW_PASSWORD must be set in .env")
    sys.exit(1)

AUTH = (USERNAME, PASSWORD)
HEADERS = {"Accept": "application/json"}

# Fields per SERVICENOW_DOMAIN.md and TRIAGE_SKILL.md
INCIDENT_FIELDS = (
    "number,short_description,description,category,subcategory,"
    "priority,state,assigned_to,opened_by,opened_at,cmdb_ci,"
    "caller_id,impact,urgency,work_notes,comments,close_notes,"
    "resolved_at,close_code,sys_id"
)

CI_FIELDS = (
    "name,sys_class_name,environment,operational_status,"
    "owned_by,location,sys_id"
)

CHANGE_FIELDS = (
    "number,short_description,state,type,risk,"
    "start_date,end_date,assigned_to,cmdb_ci,sys_id"
)

SIMILAR_INCIDENT_FIELDS = (
    "number,short_description,category,subcategory,priority,"
    "state,resolved_at,close_notes,close_code,assigned_to"
)

# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------


def table_api_get(table: str, query: str, fields: str,
                  display_value: str = "true",
                  limit: int = 50,
                  offset: int = 0) -> list | None:
    """GET from ServiceNow Table API. Returns list of records or None on error."""
    url = f"{INSTANCE_URL}/api/now/table/{table}"
    params = {
        "sysparm_query": query,
        "sysparm_fields": fields,
        "sysparm_display_value": display_value,
        "sysparm_limit": str(limit),
        "sysparm_offset": str(offset),
    }
    try:
        resp = requests.get(url, auth=AUTH, headers=HEADERS, params=params,
                            timeout=30)
        if resp.status_code != 200:
            print(f"  WARNING: {table} query returned HTTP {resp.status_code}: "
                  f"{resp.text[:200]}")
            return None
        return resp.json().get("result", [])
    except requests.RequestException as exc:
        print(f"  WARNING: {table} request failed: {exc}")
        return None


# ---------------------------------------------------------------------------
# Extraction steps
# ---------------------------------------------------------------------------


def list_incident_summaries(page_size: int = 100, query: str = "") -> list[dict]:
    """List all incidents with pagination."""
    print(f"\nListing incidents from ServiceNow (page size={page_size}) ...")
    all_records: list[dict] = []
    offset = 0
    fields = "number,priority"
    while True:
        records = table_api_get(
            "incident",
            query,
            fields,
            display_value="true",
            limit=page_size,
            offset=offset,
        )
        if records is None:
            print("  WARNING: Failed to fetch incident list page.")
            break
        if not records:
            break
        all_records.extend(records)
        offset += len(records)
        print(f"  Retrieved {len(all_records)} incidents ...")
        if len(records) < page_size:
            break

    print(f"  OK — total incidents discovered: {len(all_records)}")
    return all_records


def _resolve_ref(field_value) -> tuple:
    """Extract display name and sys_id from a reference field value.

    ServiceNow reference fields can be:
      - a plain string (when display_value=false)
      - a dict {"display_value": "...", "link": ".../sys_id"} (when display_value=true)
    Returns (display_name, sys_id_or_None).
    """
    if isinstance(field_value, dict):
        display = field_value.get("display_value", "")
        link = field_value.get("link", "")
        # sys_id is the last path segment of the link
        sys_id = link.rstrip("/").rsplit("/", 1)[-1] if link else None
        return display, sys_id
    return str(field_value) if field_value else "", None


def fetch_cmdb_ci(incident: dict) -> dict | None:
    """Step 2: Fetch the Configuration Item linked to the incident."""
    ci_raw = incident.get("cmdb_ci", "")
    if not ci_raw:
        print("\n[2/4] No CI linked to this incident — skipping CMDB lookup.")
        return None

    ci_display, ci_sys_id = _resolve_ref(ci_raw)
    print(f"\n[2/4] Fetching CMDB CI: {ci_display} ...")

    # If we couldn't extract sys_id from the link, fetch it with display_value=false
    if not ci_sys_id:
        raw_records = table_api_get("incident",
                                    f"number={incident.get('number', '')}",
                                    "cmdb_ci",
                                    display_value="false")
        if raw_records and raw_records[0].get("cmdb_ci"):
            ci_sys_id = raw_records[0]["cmdb_ci"]

    if ci_sys_id:
        records = table_api_get("cmdb_ci",
                                f"sys_id={ci_sys_id}",
                                CI_FIELDS)
    else:
        # Fallback: search by name
        records = table_api_get("cmdb_ci",
                                f"name={ci_display}",
                                CI_FIELDS)

    if not records:
        print(f"  WARNING: CI '{ci_display}' not found in CMDB.")
        return None

    ci = records[0]
    ci["_sys_id"] = ci.get("sys_id", ci_sys_id or "")
    print(f"  OK — retrieved CI: {ci.get('name', 'unknown')}")

    # Fetch relationships
    if ci["_sys_id"]:
        rels = table_api_get("cmdb_rel_ci",
                             f"parent={ci['_sys_id']}^ORchild={ci['_sys_id']}",
                             "parent,child,type",
                             display_value="true")
        ci["_relationships"] = rels or []
    else:
        ci["_relationships"] = []

    return ci


def fetch_recent_changes(ci: dict | None, ticket_number: str) -> list:
    """Step 3: Fetch change requests on the CI from the last 72 hours."""
    if not ci or not ci.get("_sys_id"):
        print("\n[3/4] No CI available — skipping change history.")
        return []

    print(f"\n[3/4] Fetching changes on CI in last 72 hours ...")
    query = (f"cmdb_ci={ci['_sys_id']}"
             f"^sys_created_on>=javascript:gs.daysAgoStart(3)")
    records = table_api_get("change_request", query, CHANGE_FIELDS)
    if records is None:
        records = []
    print(f"  OK — {len(records)} change(s) found.")
    return records


def fetch_similar_incidents(ci: dict | None, ticket_number: str) -> list:
    """Step 4: Fetch resolved incidents on the same CI from the last 90 days."""
    if not ci or not ci.get("_sys_id"):
        print("\n[4/4] No CI available — skipping similar incident search.")
        return []

    print(f"\n[4/4] Fetching similar resolved incidents (last 90 days) ...")
    query = (f"cmdb_ci={ci['_sys_id']}"
             f"^state=6"
             f"^resolved_at>=javascript:gs.daysAgoStart(90)"
             f"^number!={ticket_number}")
    records = table_api_get("incident", query, SIMILAR_INCIDENT_FIELDS)
    if records is None:
        records = []
    print(f"  OK — {len(records)} similar incident(s) found.")
    return records


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


def _display_val(val) -> str:
    """Convert a field value to a display string."""
    if isinstance(val, dict):
        return val.get("display_value", str(val))
    return str(val) if val is not None else ""


def print_section(title: str, data, indent: int = 2):
    """Print a formatted section of the extraction report."""
    prefix = " " * indent
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")
    if isinstance(data, dict):
        for key, val in data.items():
            if key.startswith("_"):
                continue
            print(f"{prefix}{key:25s}: {_display_val(val)}")
    elif isinstance(data, list):
        if not data:
            print(f"{prefix}(none)")
        for i, item in enumerate(data, 1):
            print(f"{prefix}--- Record {i} ---")
            for key, val in item.items():
                if key.startswith("_"):
                    continue
                print(f"{prefix}  {key:23s}: {_display_val(val)}")
    else:
        print(f"{prefix}{data}")


def print_report(incident, ci, changes, similar):
    """Print the full structured extraction report."""
    print("\n")
    print("=" * 60)
    print("       SERVICENOW TICKET EXTRACTION REPORT")
    print("=" * 60)

    print_section("INCIDENT DETAILS", incident)

    if ci:
        print_section("CONFIGURATION ITEM (CMDB)", ci)
        rels = ci.get("_relationships", [])
        if rels:
            print_section("CI RELATIONSHIPS", rels)
    else:
        print_section("CONFIGURATION ITEM (CMDB)", "No CI linked")

    print_section("RECENT CHANGES (last 72 hours)", changes)
    print_section("SIMILAR RESOLVED INCIDENTS (last 90 days)", similar)


def priority_folder(priority_value: Any) -> str:
    """Map ServiceNow priority display values to folder names."""
    value = _display_val(priority_value).strip().lower()
    if value.startswith("1"):
        return "priority_1_critical"
    if value.startswith("2"):
        return "priority_2_high"
    if value.startswith("3"):
        return "priority_3_moderate"
    if value.startswith("4"):
        return "priority_4_low"
    if value.startswith("5"):
        return "priority_5_planning"
    return "priority_unknown"


def save_raw_json_in_dir(ticket_number: str, incident, ci, changes, similar, out_dir: Path):
    """Save all raw API responses to a caller-provided output directory."""
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "ticket_number": ticket_number,
        "incident": incident,
        "cmdb_ci": ci,
        "recent_changes": changes,
        "similar_incidents": similar,
    }
    out_path = out_dir / f"{ticket_number}_raw.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)
    return out_path


def extract_incident_payload(incident: dict) -> dict | None:
    """Extract related payload using an already-listed incident record."""
    ticket_number = _display_val(incident.get("number", "")).upper()
    if not ticket_number:
        return None
    print(f"\n[1/4] Using listed incident {ticket_number}")
    ci = fetch_cmdb_ci(incident)
    changes = fetch_recent_changes(ci, ticket_number)
    similar = fetch_similar_incidents(ci, ticket_number)
    return {
        "incident": incident,
        "cmdb_ci": ci,
        "recent_changes": changes,
        "similar_incidents": similar,
    }


def run_bulk_extraction(mode: str, sample_limit: int | None = None, page_size: int = 100) -> int:
    """Extract incidents from the instance and write them to priority-based folders."""
    extraction_root = Path("data/extractions")
    extraction_root.mkdir(parents=True, exist_ok=True)

    query = ""
    if mode == "recent_day":
        query = "sys_created_on>=javascript:gs.daysAgoStart(1)"
        print("Filtering incidents to last day only.")

    all_summaries = list_incident_summaries(page_size=page_size, query=query)
    summaries = all_summaries
    if sample_limit is not None:
        summaries = summaries[:sample_limit]
        print(f"Processing sample of {len(summaries)} incidents ...")

    manifest: dict[str, Any] = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "mode": mode,
        "requested_sample_limit": sample_limit,
        "page_size": page_size,
        "source_query": query,
        "totals": {
            "discovered": len(all_summaries),
            "selected": len(summaries),
            "processed": 0,
            "succeeded": 0,
            "failed": 0,
        },
        "failures": [],
        "outputs": [],
    }

    for idx, summary in enumerate(summaries, start=1):
        ticket_number = _display_val(summary.get("number", "")).upper()
        if not ticket_number:
            continue
        print(f"\n[{idx}/{len(summaries)}] Extracting {ticket_number}")
        manifest["totals"]["processed"] += 1

        incident_full = table_api_get(
            "incident",
            f"number={ticket_number}",
            INCIDENT_FIELDS,
            display_value="true",
            limit=1,
            offset=0,
        )
        if not incident_full:
            manifest["totals"]["failed"] += 1
            manifest["failures"].append({
                "ticket_number": ticket_number,
                "reason": "validation_fetch_failed",
            })
            continue

        payload = extract_incident_payload(incident_full[0])
        if not payload:
            manifest["totals"]["failed"] += 1
            manifest["failures"].append({
                "ticket_number": ticket_number,
                "reason": "incident_not_found_or_fetch_error",
            })
            continue

        folder = priority_folder(payload["incident"].get("priority"))
        out_path = save_raw_json_in_dir(
            ticket_number,
            payload["incident"],
            payload["cmdb_ci"],
            payload["recent_changes"],
            payload["similar_incidents"],
            extraction_root / folder,
        )
        manifest["totals"]["succeeded"] += 1
        manifest["outputs"].append({
            "ticket_number": ticket_number,
            "priority_folder": folder,
            "path": out_path.relative_to(extraction_root).as_posix(),
        })
        print(f"  Saved to: {out_path}")

    manifest["completed_at"] = datetime.now(timezone.utc).isoformat()
    manifest_path = extraction_root / "run_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print("\nBulk extraction complete.")
    print(f"  Discovered: {manifest['totals']['discovered']}")
    print(f"  Selected:   {manifest['totals']['selected']}")
    print(f"  Processed:  {manifest['totals']['processed']}")
    print(f"  Succeeded:  {manifest['totals']['succeeded']}")
    print(f"  Failed:     {manifest['totals']['failed']}")
    print(f"  Manifest:   {manifest_path}")

    return 0 if manifest["totals"]["failed"] == 0 else 1


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Extract ServiceNow incidents and related data.")
    parser.add_argument("--all", action="store_true",
                        help="Extract all incidents from the instance")
    parser.add_argument("--recent-day", action="store_true",
                        help="Extract incidents created in the last day")
    parser.add_argument("--sample-limit", type=int, default=None,
                        help="Only process first N incidents")
    parser.add_argument("--page-size", type=int, default=100,
                        help="Incident listing page size")
    args = parser.parse_args()

    if args.sample_limit is not None and args.sample_limit <= 0:
        print("ERROR: --sample-limit must be greater than 0")
        sys.exit(2)
    if args.page_size <= 0:
        print("ERROR: --page-size must be greater than 0")
        sys.exit(2)
    if args.all and args.recent_day:
        parser.error("choose only one mode: --all or --recent-day")
    if not args.all and not args.recent_day:
        parser.error("you must provide either --all or --recent-day")

    mode = "all" if args.all else "recent_day"
    exit_code = run_bulk_extraction(
        mode=mode,
        sample_limit=args.sample_limit,
        page_size=args.page_size,
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
