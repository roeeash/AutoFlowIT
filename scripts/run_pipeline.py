"""
Pipeline Orchestrator — Run all 5 backend stages of the IT Resolution
Agent pipeline automatically.

Auto-detects unprocessed tickets and runs them through:
  Stage 1: Extraction (ServiceNow REST API)
  Stage 2: Knowledge Search + LLM Enhancement (LanceDB + OpenRouter)
  Stage 3: Diagnostics (CMDB, changes, patterns, KB integration)
  Stage 4: Confidence Scoring (4-component rubric + thresholds)
  Stage 5: Resolution Plan (step-by-step with citations)

Usage:
    python scripts/run_pipeline.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

_SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPTS_DIR.parent
sys.path.insert(0, str(_SCRIPTS_DIR))

# Stage 1
from extract_ticket import run_bulk_extraction  # noqa: E402

# Stage 3 (imported before Stage 2 because Stage 2 imports from it)
from run_diagnostics import (  # noqa: E402
    discover_all_extractions,
    find_extraction,
    run_single as diagnostics_run_single,
)

# Stage 2 (internally imports from run_diagnostics + openrouter_api_call)
from run_knowledge_search import run_one as knowledge_search_run_one  # noqa: E402

# Stage 4
from run_confidence_scoring import run_single as confidence_run_single  # noqa: E402

# Stage 5
from run_resolution_plan import run_single as resolution_run_single  # noqa: E402

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

STAGE_NAMES = {
    1: "Extraction",
    2: "Knowledge Search + LLM Enhancement",
    3: "Diagnostics",
    4: "Confidence Scoring",
    5: "Resolution Plan",
}

# ---------------------------------------------------------------------------
# Auto-detection: find first missing stage per ticket
# ---------------------------------------------------------------------------


def _find_first_missing_stage(ticket: str, folder: str) -> int | None:
    """Return the first stage (2-5) whose output file is missing, or None if all complete."""
    checks = {
        2: PROJECT_ROOT / "data" / "knowledge_search" / folder / f"{ticket}_search_results.json",
        3: PROJECT_ROOT / "data" / "diagnostics" / folder / f"{ticket}_diagnostic.json",
        4: PROJECT_ROOT / "data" / "confidence" / folder / f"{ticket}_confidence.json",
        5: PROJECT_ROOT / "data" / "resolution_plans" / folder / f"{ticket}_resolution.json",
    }
    for stage_num in (2, 3, 4, 5):
        if not checks[stage_num].exists():
            return stage_num
    return None


# ---------------------------------------------------------------------------
# Stage runners
# ---------------------------------------------------------------------------


def _run_stage(stage_num: int, ticket: str, folder: str) -> tuple[bool, str | None]:
    """Run a single stage for a ticket. Returns (success, error_message)."""
    if stage_num == 2:
        knowledge_search_run_one(ticket, folder, quiet=True)
        return True, None

    if stage_num == 3:
        extraction, _ = find_extraction(ticket)
        if not extraction:
            return False, "No extraction found"
        diagnostics_run_single(ticket, folder, extraction, quiet=True)
        return True, None

    if stage_num == 4:
        out_path, result = confidence_run_single(ticket, folder, quiet=True)
        if result is None:
            return False, "Missing prerequisite data"
        return True, None

    if stage_num == 5:
        out_path, result = resolution_run_single(ticket, folder, quiet=True)
        if result is None:
            return False, "Missing prerequisite data"
        return True, None

    return False, f"Unknown stage {stage_num}"


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------


def run_pipeline() -> int:
    """Run the full pipeline. Returns exit code (0 = success, 1 = failures)."""
    pipeline_start = time.time()

    # ── Stage 1: Extraction ──────────────────────────────────────────────
    print(f"\n{'═' * 50}")
    print(f"  STAGE 1/5: {STAGE_NAMES[1]}")
    print(f"{'═' * 50}")
    extraction_code = run_bulk_extraction("all")

    # ── Discovery ────────────────────────────────────────────────────────
    print(f"\n{'═' * 50}")
    print("  DISCOVERY: Scanning for unprocessed tickets...")
    print(f"{'═' * 50}")

    all_tickets = discover_all_extractions()
    if not all_tickets:
        print("  No extraction files found. Nothing to process.")
        return extraction_code

    work_list = []
    for ticket, folder in all_tickets:
        first_missing = _find_first_missing_stage(ticket, folder)
        if first_missing is not None:
            work_list.append((ticket, folder, first_missing))

    complete_count = len(all_tickets) - len(work_list)
    print(f"  Total tickets:    {len(all_tickets)}")
    print(f"  Already complete: {complete_count}")
    print(f"  To process:       {len(work_list)}")

    if not work_list:
        print("\n  All tickets fully processed. Nothing to do.")
        elapsed = time.time() - pipeline_start
        print(f"\n  Pipeline finished in {elapsed:.1f}s")
        return 0

    # ── Stages 2-5: Process each ticket ──────────────────────────────────
    # results[ticket] = {stage_num: ("ok"|"failed"|"skipped", detail)}
    results: dict[str, dict[int, tuple[str, str | None]]] = {}

    for idx, (ticket, folder, start_stage) in enumerate(work_list, 1):
        results[ticket] = {}
        upstream_failed = False

        for stage_num in range(2, 6):
            if stage_num < start_stage:
                continue  # Already has output for this stage

            # Print stage header once per stage transition across tickets
            if idx == 1 or stage_num == start_stage:
                _print_stage_header_if_needed(stage_num, work_list, start_stage, idx)

            if upstream_failed:
                results[ticket][stage_num] = ("skipped", "upstream stage failed")
                print(f"  [{idx}/{len(work_list)}] {ticket} Stage {stage_num} ... SKIPPED (upstream failure)")
                continue

            print(f"  [{idx}/{len(work_list)}] {ticket} Stage {stage_num} ... ", end="", flush=True)
            try:
                ok, error = _run_stage(stage_num, ticket, folder)
                if ok:
                    results[ticket][stage_num] = ("ok", None)
                    print("OK")
                else:
                    results[ticket][stage_num] = ("failed", error)
                    print(f"FAILED: {error}")
                    upstream_failed = True
            except Exception as e:
                results[ticket][stage_num] = ("failed", str(e))
                print(f"FAILED: {e}")
                upstream_failed = True

    # ── Summary ──────────────────────────────────────────────────────────
    elapsed = time.time() - pipeline_start
    _print_summary(results, work_list, len(all_tickets), elapsed)

    has_failures = any(
        status == "failed"
        for ticket_results in results.values()
        for status, _ in ticket_results.values()
    )
    return 1 if has_failures else 0


def _print_stage_header_if_needed(stage_num, work_list, start_stage, idx):
    """Print a stage header when entering a new stage."""
    # Only print header for the first ticket that hits this stage
    if idx == 1 and stage_num == start_stage:
        print(f"\n{'═' * 50}")
        print(f"  STAGE {stage_num}/5: {STAGE_NAMES[stage_num]}")
        print(f"{'═' * 50}")


def _print_summary(results, work_list, total_tickets, elapsed):
    """Print the final pipeline summary."""
    print(f"\n{'═' * 56}")
    print(f"  PIPELINE COMPLETE — {elapsed:.1f}s")
    print(f"{'═' * 56}")
    print(f"  Tickets processed: {len(work_list)} / {total_tickets}")
    print()

    # Per-stage counts
    print(f"  {'Stage':<34} {'OK':>4}  {'Fail':>4}  {'Skip':>4}")
    print(f"  {'─' * 34} {'─' * 4}  {'─' * 4}  {'─' * 4}")
    for stage_num in range(2, 6):
        ok = fail = skip = 0
        for ticket_results in results.values():
            if stage_num in ticket_results:
                status, _ = ticket_results[stage_num]
                if status == "ok":
                    ok += 1
                elif status == "failed":
                    fail += 1
                elif status == "skipped":
                    skip += 1
        label = f"{stage_num}. {STAGE_NAMES[stage_num]}"
        print(f"  {label:<34} {ok:>4}  {fail:>4}  {skip:>4}")

    # Failure details
    failures = []
    for ticket, ticket_results in results.items():
        for stage_num, (status, detail) in ticket_results.items():
            if status == "failed":
                failures.append((ticket, stage_num, detail))

    if failures:
        print(f"\n  FAILURES:")
        for ticket, stage_num, detail in failures:
            print(f"    {ticket}  Stage {stage_num}: {detail}")

    print(f"{'═' * 56}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main():
    exit_code = run_pipeline()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
