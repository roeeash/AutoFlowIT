"""
Test bulk extraction script against real ServiceNow incidents.

Usage:
    python scripts/test_extraction.py --all --sample-limit 10
    python scripts/test_extraction.py --recent-day --sample-limit 10
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

# Required triage fields from prompts/TRIAGE_SKILL.md
REQUIRED_FIELDS = [
    ("number", "incident_number"),
    ("short_description", "short_description"),
    ("description", "long_description"),
    ("category", "category"),
    ("subcategory", "subcategory"),
    ("priority", "priority"),
    ("state", "state"),
    ("assigned_to", "assigned_to"),
    ("opened_by", "opened_by"),
    ("opened_at", "opened_at"),
    ("cmdb_ci", "affected_ci"),
    ("caller_id", "affected_user"),
    ("work_notes", "work_notes"),
]

PRIORITY_FOLDERS = {
    "priority_1_critical",
    "priority_2_high",
    "priority_3_moderate",
    "priority_4_low",
    "priority_5_planning",
    "priority_unknown",
}


def expected_priority_folder(priority_value: object) -> str:
    """Map ServiceNow priority display values to expected folder names."""
    value = str(priority_value or "").strip().lower()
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


def run_bulk_extraction(mode_flag: str, sample_limit: int, page_size: int) -> int:
    """Run extract_ticket.py in instance mode and return the exit code."""
    print(f"Running extraction ({mode_flag}, sample_limit={sample_limit}, page_size={page_size}) ...")
    print("=" * 60)
    cmd = [sys.executable, "scripts/extract_ticket.py", mode_flag, "--page-size", str(page_size)]
    if sample_limit is not None:
        cmd.extend(["--sample-limit", str(sample_limit)])
    result = subprocess.run(
        cmd,
        cwd=Path(__file__).resolve().parent.parent,
    )
    print("=" * 60)
    return result.returncode


def validate_bulk_outputs(max_files_to_check: int = 5) -> bool:
    """Validate manifest and a sample of generated incident files."""
    extraction_root = Path("data/extractions")
    manifest_path = extraction_root / "run_manifest.json"

    if not manifest_path.exists():
        print(f"\nFAIL: Bulk manifest not found at {manifest_path}")
        return False

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    if manifest.get("mode") not in {"all", "recent_day"}:
        print("\nFAIL: Manifest mode is invalid.")
        return False

    totals = manifest.get("totals", {})
    required_total_keys = {"discovered", "processed", "succeeded", "failed"}
    if not required_total_keys.issubset(set(totals.keys())):
        print("\nFAIL: Manifest totals section is missing required keys.")
        return False

    outputs = manifest.get("outputs", [])
    if not isinstance(outputs, list):
        print("\nFAIL: Manifest outputs is invalid.")
        return False

    json_files = [extraction_root / output.get("path", "") for output in outputs]

    print("\nBulk Output Validation")
    print("-" * 60)
    print(f"  Manifest discovered: {totals.get('discovered', 0)}")
    print(f"  Manifest processed:  {totals.get('processed', 0)}")
    print(f"  Manifest succeeded:  {totals.get('succeeded', 0)}")
    print(f"  Manifest failed:     {totals.get('failed', 0)}")
    print(f"  Output files listed: {len(json_files)}")

    if totals.get("succeeded", 0) != len(json_files):
        print("  FAIL: Manifest succeeded count does not match outputs list count.")
        return False

    sample_files = sorted(json_files)[:max_files_to_check]
    all_ok = True
    for file_path in sample_files:
        if not file_path.exists():
            print(f"  FAIL: Missing output file listed in manifest: {file_path}")
            all_ok = False
            continue

        with open(file_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        incident = payload.get("incident", {})
        missing = [json_key for json_key, _ in REQUIRED_FIELDS if json_key not in incident]
        if missing:
            print(f"  FAIL: {file_path.name} missing required fields: {missing}")
            all_ok = False
        else:
            print(f"  PASS: {file_path.name} has required incident fields")

        filename_ticket = file_path.name.replace("_raw.json", "")
        payload_ticket = payload.get("ticket_number", "")
        incident_ticket = incident.get("number", "")
        if not (filename_ticket == payload_ticket == incident_ticket):
            print(f"  FAIL: Ticket mismatch in {file_path.name}")
            all_ok = False

        if file_path.parent.name not in PRIORITY_FOLDERS:
            print(f"  FAIL: Unexpected priority folder {file_path.parent.name}")
            all_ok = False
        expected_folder = expected_priority_folder(incident.get("priority"))
        if file_path.parent.name != expected_folder:
            print(f"  FAIL: Wrong folder for {file_path.name}; expected {expected_folder}")
            all_ok = False

    if all_ok:
        print("  PASS: Bulk output structure and sample payloads look valid.")
    return all_ok


def main():
    parser = argparse.ArgumentParser(
        description="Test bulk extraction using real tickets from ServiceNow.")
    parser.add_argument("--all", action="store_true",
                        help="Test full-instance extraction")
    parser.add_argument("--recent-day", action="store_true",
                        help="Test last-day extraction")
    parser.add_argument("--sample-limit", type=int, default=10,
                        help="Sample size for extraction test")
    parser.add_argument("--page-size", type=int, default=100,
                        help="Page size for incident listing")
    args = parser.parse_args()

    if args.all and args.recent_day:
        parser.error("choose only one mode: --all or --recent-day")
    if not args.all and not args.recent_day:
        parser.error("you must provide either --all or --recent-day")

    mode_flag = "--all" if args.all else "--recent-day"
    exit_code = run_bulk_extraction(mode_flag, args.sample_limit, args.page_size)
    if exit_code != 0:
        print(f"\nExtraction exited with code {exit_code}")
        print("Attempting validation on generated output anyway ...\n")

    all_passed = validate_bulk_outputs()
    if all_passed:
        print(f"\n{'=' * 60}")
        print("RESULT: BULK CHECKS PASSED")
        print(f"{'=' * 60}")
        sys.exit(0)
    print(f"\n{'=' * 60}")
    print("RESULT: BULK CHECKS FAILED")
    print(f"{'=' * 60}")
    sys.exit(1)


if __name__ == "__main__":
    main()
