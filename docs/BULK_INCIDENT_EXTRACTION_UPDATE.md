# Bulk Incident Extraction Update

## Previous State

- The extractor in `scripts/extract_ticket.py` was primarily single-ticket driven (`python scripts/extract_ticket.py INC...`).
- There was no instance-driven workflow to pull all incidents or a last-day subset directly from ServiceNow.
- Ticket extraction could be tested with a known/dummy ticket number pattern, which risked relying on assumptions instead of fully instance-discovered records.
- Output organization was flat/non-standard for bulk operations (no enforced priority-based foldering strategy for bulk runs).
- There was no robust run-scoped manifest structure to track:
  - discovered vs processed records
  - per-ticket failures
  - exact output files for the specific run
- Validation in `scripts/test_extraction.py` still included single-ticket flow and did not fully enforce run-scoped checks for bulk output consistency.

## What Was Implemented

### 1) Extraction modes changed to instance-driven operation

Updated `scripts/extract_ticket.py` so extraction is now driven by ServiceNow listing results:

- `--all`: extract from all incidents returned by the instance.
- `--recent-day`: extract incidents created in the last day (`sys_created_on>=javascript:gs.daysAgoStart(1)`).

Single-ticket CLI extraction path was removed from active flow per request.

### 2) Pagination and incident discovery

Implemented paginated listing using Table API with `sysparm_limit` and `sysparm_offset`:

- Added paging support to `table_api_get(...)`.
- Added listing helper for incident summaries (`number`, `priority`) with page iteration.
- Incident numbers are now discovered from the instance list query, not manually assumed.

### 3) Real-ticket validation before enrichment

For each discovered incident number in bulk mode:

- The script performs a record fetch from ServiceNow (`incident` table with `number=...`) before enrichment.
- If validation fetch fails, the ticket is recorded in manifest failures and skipped.

This guarantees extraction proceeds only on records resolved from the real instance query path.

### 4) Priority-based output organization

Implemented priority routing under `data/extractions`:

- `priority_1_critical`
- `priority_2_high`
- `priority_3_moderate`
- `priority_4_low`
- `priority_5_planning`
- `priority_unknown`

Each incident is saved as `<INC_NUMBER>_raw.json` in the mapped priority folder.

### 5) Run manifest and resiliency tracking

`data/extractions/run_manifest.json` now includes run metadata and accountability:

- `mode` (`all` or `recent_day`)
- `source_query`
- `started_at`, `completed_at`
- `requested_sample_limit`, `page_size`
- `totals`:
  - `discovered`
  - `selected`
  - `processed`
  - `succeeded`
  - `failed`
- `failures` (ticket + reason)
- `outputs` list with:
  - `ticket_number`
  - `priority_folder`
  - relative output `path`

Script behavior is continue-on-error for per-ticket failures.

### 6) Test script modernization for bulk/real-instance usage

Updated `scripts/test_extraction.py`:

- Removed single-ticket validation mode.
- Added extraction test modes:
  - `--all`
  - `--recent-day`
- Validation now reads run-scoped `outputs` from manifest (instead of scanning all historical files), avoiding false mismatches from previous runs.
- Added checks for:
  - required incident fields
  - ticket consistency (`filename == payload.ticket_number == incident.number`)
  - correct priority-folder routing based on incident priority

## Bug Fixes Applied During Implementation

- Fixed incorrect CMDB warning variable in extractor (`ci_value` -> `ci_display`).
- Refined manifest semantics:
  - `discovered` now reflects total discovered before sampling.
  - `selected` reflects count after applying sample limit.
- Improved path handling for manifest outputs by storing relative paths.

## Validation Executed

The following commands were run against the configured real ServiceNow instance credentials in `.env`:

1. Syntax check:
   - `python -m py_compile scripts/extract_ticket.py scripts/test_extraction.py`
2. Recent-day sample validation:
   - `python scripts/test_extraction.py --recent-day --sample-limit 5 --page-size 100`
3. All-incidents sample validation:
   - `python scripts/test_extraction.py --all --sample-limit 3 --page-size 100`

Observed results:

- `--recent-day` run completed with zero discovered incidents in that time window and passed validation.
- `--all` sample run discovered real incidents from the instance, extracted sampled records, wrote them to priority folders, and passed validation checks.

## Current Result

The extraction pipeline now supports only instance-driven real-ticket workflows (all incidents or last-day incidents), organizes outputs by priority folders, and validates run integrity with a manifest-backed bulk test flow.
