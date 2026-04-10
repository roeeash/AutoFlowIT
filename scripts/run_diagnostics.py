"""
Stage 2: Diagnostics — Investigate root cause using CMDB, change history,
and incident patterns.

Usage:
    python scripts/run_diagnostics.py INC0000001
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Import helpers from the extraction script
sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_ticket import (  # noqa: E402
    table_api_get,
    _resolve_ref,
    _display_val,
    CHANGE_FIELDS,
    SIMILAR_INCIDENT_FIELDS,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

KEYWORD_PATTERNS = {
    "certificate_expiry": [
        "certificate", "expired", "expiry", "ssl", "tls",
        "authentication", "401", "403", "credential",
    ],
    "resource_exhaustion": [
        "slow", "timeout", "memory", "disk", "cpu", "performance",
        "out of memory", "oom", "latency", "capacity",
    ],
    "network_firewall": [
        "connection", "firewall", "port", "dns", "connectivity",
        "network", "unreachable", "refused", "proxy",
    ],
}

# ---------------------------------------------------------------------------
# Locate extraction data
# ---------------------------------------------------------------------------


def find_extraction(ticket_number: str) -> tuple[dict, str] | tuple[None, None]:
    """Find and load the raw extraction JSON for a ticket.

    Returns (data, priority_folder_name) or (None, None).
    """
    base = Path("data/extractions")
    for json_file in base.rglob(f"{ticket_number}_raw.json"):
        with open(json_file, "r", encoding="utf-8") as f:
            return json.load(f), json_file.parent.name
    return None, None


# ---------------------------------------------------------------------------
# Diagnostic Step 1: CI Profile
# ---------------------------------------------------------------------------


def build_ci_profile(extraction: dict) -> dict:
    """Extract CI profile from the extraction data."""
    ci = extraction.get("cmdb_ci")
    if not ci:
        return {"_gap": True, "message": "No CI linked to this incident"}

    return {
        "_gap": False,
        "ci_name": _display_val(ci.get("name")),
        "ci_class": _display_val(ci.get("sys_class_name")),
        "ci_environment": _display_val(ci.get("environment")) or "[not provided]",
        "ci_status": _display_val(ci.get("operational_status")),
        "ci_owner": _display_val(ci.get("owned_by")) or "[not provided]",
        "ci_location": _display_val(ci.get("location")) or "[not provided]",
        "ci_sys_id": ci.get("_sys_id", ""),
    }


# ---------------------------------------------------------------------------
# Diagnostic Step 2: Dependency Chain Mapping
# ---------------------------------------------------------------------------


def _classify_relationships(ci: dict) -> dict:
    """Classify CI relationships into upstream/downstream/other."""
    rels = ci.get("_relationships", [])
    ci_sys_id = ci.get("_sys_id", "")
    upstream = []
    downstream = []
    other = []

    for rel in rels:
        rel_type = _display_val(rel.get("type", ""))
        parent_display, parent_id = _resolve_ref(rel.get("parent", ""))
        child_display, child_id = _resolve_ref(rel.get("child", ""))

        entry = {
            "type": rel_type,
            "parent": parent_display,
            "parent_sys_id": parent_id,
            "child": child_display,
            "child_sys_id": child_id,
        }

        rel_lower = rel_type.lower()
        if "depends on" in rel_lower:
            # The affected CI depends on the parent — parent is upstream
            if child_id == ci_sys_id:
                entry["ci_name"] = parent_display
                entry["ci_sys_id"] = parent_id
                upstream.append(entry)
            else:
                entry["ci_name"] = child_display
                entry["ci_sys_id"] = child_id
                downstream.append(entry)
        elif "used by" in rel_lower:
            if parent_id == ci_sys_id:
                entry["ci_name"] = child_display
                entry["ci_sys_id"] = child_id
                downstream.append(entry)
            else:
                entry["ci_name"] = parent_display
                entry["ci_sys_id"] = parent_id
                upstream.append(entry)
        elif "runs on" in rel_lower or "hosted on" in rel_lower:
            # The CI runs on / is hosted on the parent — parent is upstream
            if child_id == ci_sys_id:
                entry["ci_name"] = parent_display
                entry["ci_sys_id"] = parent_id
                upstream.append(entry)
            else:
                entry["ci_name"] = child_display
                entry["ci_sys_id"] = child_id
                downstream.append(entry)
        else:
            other.append(entry)

    return {"upstream": upstream, "downstream": downstream, "other": other}


def check_upstream_health(upstream_cis: list) -> list:
    """For each upstream CI, check for open incidents (4h) and changes (72h)."""
    results = []
    for dep in upstream_cis:
        sys_id = dep.get("ci_sys_id")
        if not sys_id:
            continue

        ci_name = dep.get("ci_name", "unknown")

        # Open incidents in last 4 hours
        open_incidents = table_api_get(
            "incident",
            f"cmdb_ci={sys_id}^state!=6^state!=7"
            f"^opened_at>=javascript:gs.hoursAgoStart(4)",
            "number,short_description,priority,state",
        ) or []

        # Changes in last 72 hours
        recent_changes = table_api_get(
            "change_request",
            f"cmdb_ci={sys_id}^sys_created_on>=javascript:gs.daysAgoStart(3)",
            CHANGE_FIELDS,
        ) or []

        results.append({
            "ci_name": ci_name,
            "ci_sys_id": sys_id,
            "open_incidents_4h": open_incidents,
            "recent_changes_72h": recent_changes,
        })

    return results


def build_dependency_map(extraction: dict) -> dict:
    """Build the dependency chain map with upstream health checks."""
    ci = extraction.get("cmdb_ci")
    if not ci:
        return {"_gap": True, "upstream": [], "downstream": [], "other": [],
                "upstream_health": []}

    classified = _classify_relationships(ci)
    upstream_health = check_upstream_health(classified["upstream"])

    return {
        "_gap": False,
        "upstream": classified["upstream"],
        "downstream": classified["downstream"],
        "other": classified["other"],
        "upstream_health": upstream_health,
    }


# ---------------------------------------------------------------------------
# Diagnostic Step 3: Change Investigation
# ---------------------------------------------------------------------------


def _parse_datetime(val) -> datetime | None:
    """Parse a ServiceNow datetime string."""
    s = _display_val(val).strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%m/%d/%Y %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def investigate_changes(extraction: dict, upstream_health: list) -> dict:
    """Assess all changes for timing/scope correlation with the incident."""
    incident = extraction.get("incident", {})
    incident_opened = _parse_datetime(incident.get("opened_at"))
    incident_category = _display_val(incident.get("category", "")).lower()
    incident_subcategory = _display_val(incident.get("subcategory", "")).lower()
    incident_desc = _display_val(incident.get("short_description", "")).lower()

    # Collect all changes: from extraction + upstream CIs
    all_changes = []
    for chg in extraction.get("recent_changes", []):
        all_changes.append({"change": chg, "source": "affected_ci"})
    for health in upstream_health:
        for chg in health.get("recent_changes_72h", []):
            all_changes.append({
                "change": chg,
                "source": f"upstream:{health['ci_name']}",
            })

    assessed = []
    for item in all_changes:
        chg = item["change"]
        chg_number = _display_val(chg.get("number", ""))
        chg_desc = _display_val(chg.get("short_description", "")).lower()
        chg_state = _display_val(chg.get("state", "")).lower()
        chg_end = _parse_datetime(chg.get("end_date"))

        # Timing correlation: incident opened within 4 hours after change end
        timing_flag = False
        if incident_opened and chg_end:
            delta = incident_opened - chg_end
            if 0 <= delta.total_seconds() <= 4 * 3600:
                timing_flag = True

        # Scope correlation: change description contains incident category keywords
        scope_flag = False
        scope_keywords = [incident_category, incident_subcategory]
        scope_keywords = [k for k in scope_keywords if k]
        for kw in scope_keywords:
            if kw and kw in chg_desc:
                scope_flag = True
                break
        # Also check if change desc overlaps with incident desc keywords
        if not scope_flag and incident_desc:
            desc_words = set(incident_desc.split())
            chg_words = set(chg_desc.split())
            overlap = desc_words & chg_words - {"the", "a", "an", "is", "on", "in", "to", "for"}
            if len(overlap) >= 2:
                scope_flag = True

        # State check: not closed/review means potentially incomplete
        incomplete = chg_state not in ("closed", "review", "")

        flagged = timing_flag and scope_flag

        assessed.append({
            "number": chg_number,
            "short_description": _display_val(chg.get("short_description", "")),
            "state": _display_val(chg.get("state", "")),
            "end_date": _display_val(chg.get("end_date", "")),
            "source": item["source"],
            "timing_correlation": timing_flag,
            "scope_correlation": scope_flag,
            "potentially_incomplete": incomplete,
            "flagged": flagged,
        })

    return {
        "total_changes": len(assessed),
        "flagged_changes": sum(1 for a in assessed if a["flagged"]),
        "changes": assessed,
    }


# ---------------------------------------------------------------------------
# Diagnostic Step 4: Similar Incident Analysis
# ---------------------------------------------------------------------------


def analyze_similar_incidents(extraction: dict) -> dict:
    """Analyze similar incidents from extraction + cross-CI category search."""
    incident = extraction.get("incident", {})
    ticket_number = _display_val(incident.get("number", ""))
    category = _display_val(incident.get("category", ""))
    subcategory = _display_val(incident.get("subcategory", ""))

    # From extraction: same CI, last 90 days
    same_ci_incidents = extraction.get("similar_incidents", [])

    # Additional: same category+subcategory on ANY CI, last 30 days
    cross_ci_incidents = []
    if category:
        query_parts = [f"category={category}", "state=6",
                       "resolved_at>=javascript:gs.daysAgoStart(30)",
                       f"number!={ticket_number}"]
        if subcategory:
            query_parts.insert(1, f"subcategory={subcategory}")
        query = "^".join(query_parts)
        fields = SIMILAR_INCIDENT_FIELDS + ",opened_at"
        records = table_api_get("incident", query, fields) or []
        cross_ci_incidents = records

    # Analyze patterns
    all_incidents = same_ci_incidents + cross_ci_incidents
    resolution_counts: dict[str, int] = {}
    for inc in all_incidents:
        close_code = _display_val(inc.get("close_code", "")).strip()
        if close_code:
            resolution_counts[close_code] = resolution_counts.get(close_code, 0) + 1

    # Calculate time-to-resolve for each
    analyzed = []
    seen_numbers = set()
    for inc in all_incidents:
        inc_num = _display_val(inc.get("number", ""))
        if inc_num in seen_numbers:
            continue
        seen_numbers.add(inc_num)

        opened = _parse_datetime(inc.get("opened_at"))
        resolved = _parse_datetime(inc.get("resolved_at"))
        ttr = None
        if opened and resolved:
            ttr = str(resolved - opened)

        analyzed.append({
            "number": inc_num,
            "short_description": _display_val(inc.get("short_description", "")),
            "close_notes": _display_val(inc.get("close_notes", "")),
            "close_code": _display_val(inc.get("close_code", "")),
            "time_to_resolve": ttr,
        })

    pattern_detected = any(count >= 2 for count in resolution_counts.values())

    return {
        "same_ci_count": len(same_ci_incidents),
        "cross_ci_category_count": len(cross_ci_incidents),
        "total_unique": len(analyzed),
        "pattern_detected": pattern_detected,
        "resolution_patterns": resolution_counts,
        "incidents": analyzed,
    }


# ---------------------------------------------------------------------------
# Diagnostic Step 5: Root Cause Synthesis
# ---------------------------------------------------------------------------


def _match_keywords(text: str, keywords: list[str]) -> list[str]:
    """Return which keywords appear in the text."""
    text_lower = text.lower()
    return [kw for kw in keywords if kw in text_lower]


def synthesize_root_causes(
    extraction: dict,
    ci_profile: dict,
    dependency_map: dict,
    change_investigation: dict,
    similar_analysis: dict,
) -> dict:
    """Rank root cause candidates based on evidence from all diagnostic steps."""
    incident = extraction.get("incident", {})
    description = (
        _display_val(incident.get("description", "")) + " " +
        _display_val(incident.get("short_description", ""))
    )
    category = _display_val(incident.get("category", "")).lower()

    candidates = []

    # Pattern 1: Post-Change Regression
    flagged = [c for c in change_investigation.get("changes", []) if c["flagged"]]
    if flagged:
        evidence = [f"{c['number']} ({c['source']})" for c in flagged]
        candidates.append({
            "hypothesis": "Post-Change Regression",
            "confidence": "HIGH",
            "evidence": f"Flagged changes with timing+scope correlation: {', '.join(evidence)}",
            "confirm_by": "Rollback the flagged change(s) and verify incident resolves",
        })

    # Pattern 2: Dependency Failure
    upstream_with_incidents = []
    for health in dependency_map.get("upstream_health", []):
        if health.get("open_incidents_4h"):
            upstream_with_incidents.append(health["ci_name"])
    if upstream_with_incidents:
        candidates.append({
            "hypothesis": "Dependency Failure",
            "confidence": "HIGH",
            "evidence": f"Upstream CIs with open incidents: {', '.join(upstream_with_incidents)}",
            "confirm_by": "Check if upstream incident resolution also resolves this incident",
        })

    # Pattern 3: Certificate / Credential Expiry
    cert_hits = _match_keywords(description, KEYWORD_PATTERNS["certificate_expiry"])
    if cert_hits:
        candidates.append({
            "hypothesis": "Certificate / Credential Expiry",
            "confidence": "MEDIUM",
            "evidence": f"Keywords found in description: {', '.join(cert_hits)}",
            "confirm_by": "Check certificate expiry dates and credential rotation logs on the CI",
        })

    # Pattern 4: Resource Exhaustion
    resource_hits = _match_keywords(description, KEYWORD_PATTERNS["resource_exhaustion"])
    if resource_hits:
        candidates.append({
            "hypothesis": "Resource Exhaustion",
            "confidence": "MEDIUM",
            "evidence": f"Keywords found in description: {', '.join(resource_hits)}",
            "confirm_by": "Check CPU, memory, disk metrics on the CI during incident window",
        })

    # Pattern 5: Configuration Drift
    has_recurrence = similar_analysis.get("pattern_detected", False)
    no_recent_changes = change_investigation.get("total_changes", 0) == 0
    if has_recurrence and no_recent_changes:
        candidates.append({
            "hypothesis": "Configuration Drift",
            "confidence": "MEDIUM",
            "evidence": "Recurring incidents detected with no recent changes — possible config drift",
            "confirm_by": "Compare current CI configuration against baseline/golden config",
        })

    # Pattern 6: Network / Firewall Change
    net_hits = _match_keywords(description, KEYWORD_PATTERNS["network_firewall"])
    if net_hits or category in ("network",):
        evidence_parts = []
        if net_hits:
            evidence_parts.append(f"Keywords: {', '.join(net_hits)}")
        if category == "network":
            evidence_parts.append("Incident category is Network")
        candidates.append({
            "hypothesis": "Network / Firewall Change",
            "confidence": "MEDIUM" if net_hits else "LOW",
            "evidence": "; ".join(evidence_parts),
            "confirm_by": "Check recent firewall rule changes and network ACLs on CI segment",
        })

    # If no candidates matched, add a generic low-confidence entry
    if not candidates:
        candidates.append({
            "hypothesis": "Insufficient evidence for pattern match",
            "confidence": "LOW",
            "evidence": "No strong pattern detected from changes, dependencies, or keywords",
            "confirm_by": "Manual investigation required — review logs and engage CI owner",
        })

    # Generate search queries based on top candidates
    search_queries = []
    ci_name = ci_profile.get("ci_name", "")
    short_desc = _display_val(incident.get("short_description", ""))
    if candidates:
        top = candidates[0]
        search_queries.append(f"{ci_name} {top['hypothesis'].lower()}")
    search_queries.append(f"{category} {short_desc}")
    if ci_name:
        search_queries.append(f"{ci_name} troubleshooting")

    # Overall diagnostic confidence
    high_count = sum(1 for c in candidates if c["confidence"] == "HIGH")
    if high_count >= 1:
        overall_confidence = "High"
    elif any(c["confidence"] == "MEDIUM" for c in candidates):
        overall_confidence = "Medium"
    else:
        overall_confidence = "Low"

    return {
        "candidates": candidates,
        "search_queries": search_queries,
        "overall_confidence": overall_confidence,
    }


# ---------------------------------------------------------------------------
# Report Printing
# ---------------------------------------------------------------------------


def print_diagnostic_report(
    ticket_number: str,
    ci_profile: dict,
    dependency_map: dict,
    change_investigation: dict,
    similar_analysis: dict,
    root_causes: dict,
):
    """Print the formatted diagnostic report to terminal."""
    print("\n")
    print("=" * 60)
    print("       DIAGNOSTIC REPORT")
    print("=" * 60)
    print(f"  Ticket: {ticket_number}")

    # CI Profile
    print(f"\n{'=' * 60}")
    print("  CI PROFILE")
    print(f"{'=' * 60}")
    if ci_profile.get("_gap"):
        print(f"  *** CMDB GAP: {ci_profile.get('message', 'No CI linked')} ***")
    else:
        print(f"  Name:         {ci_profile.get('ci_name', '')}")
        print(f"  Class:        {ci_profile.get('ci_class', '')}")
        print(f"  Environment:  {ci_profile.get('ci_environment', '')}")
        print(f"  Status:       {ci_profile.get('ci_status', '')}")
        print(f"  Owner:        {ci_profile.get('ci_owner', '')}")
        print(f"  Location:     {ci_profile.get('ci_location', '')}")

    # Dependency Map
    print(f"\n{'=' * 60}")
    print("  DEPENDENCY MAP")
    print(f"{'=' * 60}")
    if dependency_map.get("_gap"):
        print("  (No CI — dependency mapping skipped)")
    else:
        upstream = dependency_map.get("upstream", [])
        downstream = dependency_map.get("downstream", [])
        if upstream:
            names = [d.get("ci_name", "?") for d in upstream]
            print(f"  Upstream:     {', '.join(names)}")
        else:
            print("  Upstream:     (none)")
        if downstream:
            names = [d.get("ci_name", "?") for d in downstream]
            print(f"  Downstream:   {', '.join(names)}")
        else:
            print("  Downstream:   (none)")

        for health in dependency_map.get("upstream_health", []):
            ci_name = health["ci_name"]
            n_inc = len(health.get("open_incidents_4h", []))
            n_chg = len(health.get("recent_changes_72h", []))
            status = []
            if n_inc > 0:
                status.append(f"{n_inc} open incident(s)")
            if n_chg > 0:
                status.append(f"{n_chg} change(s)")
            if status:
                print(f"  ! {ci_name}: {', '.join(status)}")

    # Change Investigation
    print(f"\n{'=' * 60}")
    print("  CHANGE INVESTIGATION")
    print(f"{'=' * 60}")
    total = change_investigation.get("total_changes", 0)
    flagged = change_investigation.get("flagged_changes", 0)
    print(f"  Changes found in last 72h: {total}")
    print(f"  Flagged (timing+scope):    {flagged}")
    for chg in change_investigation.get("changes", []):
        flag_str = "FLAGGED" if chg["flagged"] else ""
        timing_str = "YES" if chg["timing_correlation"] else "NO"
        print(f"  {chg['number']:15s} Timing: {timing_str:3s}  "
              f"Source: {chg['source']:20s}  {flag_str}")

    # Incident History
    print(f"\n{'=' * 60}")
    print("  INCIDENT HISTORY")
    print(f"{'=' * 60}")
    print(f"  Similar on this CI (90 days):    {similar_analysis.get('same_ci_count', 0)}")
    print(f"  Similar by category (30 days):   {similar_analysis.get('cross_ci_category_count', 0)}")
    print(f"  Pattern detected:                {'YES' if similar_analysis.get('pattern_detected') else 'NO'}")
    if similar_analysis.get("resolution_patterns"):
        print(f"  Resolution patterns:             {similar_analysis['resolution_patterns']}")
    for inc in similar_analysis.get("incidents", [])[:5]:
        ttr = inc.get("time_to_resolve", "?")
        print(f"  {inc['number']:15s} TTR: {ttr}  Close: {inc.get('close_code', '')}")
        if inc.get("close_notes"):
            notes = inc["close_notes"][:80]
            print(f"    Notes: {notes}")

    # Root Cause Candidates
    print(f"\n{'=' * 60}")
    print("  ROOT CAUSE CANDIDATES")
    print(f"{'=' * 60}")
    for i, cand in enumerate(root_causes.get("candidates", []), 1):
        print(f"  #{i} {cand['hypothesis']} — Confidence: {cand['confidence']}")
        print(f"     Evidence: {cand['evidence']}")
        print(f"     Confirm by: {cand['confirm_by']}")

    # Search Queries
    print(f"\n{'=' * 60}")
    print("  RECOMMENDED SEARCH QUERIES FOR KNOWLEDGE BASE")
    print(f"{'=' * 60}")
    for i, q in enumerate(root_causes.get("search_queries", []), 1):
        print(f"  Query {i}: \"{q}\"")

    # Overall
    print(f"\n{'=' * 60}")
    print(f"  DIAGNOSTIC CONFIDENCE: {root_causes.get('overall_confidence', 'Unknown')}")
    print(f"  PROCEEDING TO: KNOWLEDGE SEARCH")
    print(f"{'=' * 60}")


# ---------------------------------------------------------------------------
# Save diagnostic JSON
# ---------------------------------------------------------------------------


def save_diagnostic_json(
    ticket_number: str,
    ci_profile: dict,
    dependency_map: dict,
    change_investigation: dict,
    similar_analysis: dict,
    root_causes: dict,
    priority_folder: str = "",
) -> Path:
    """Save the full diagnostic report as JSON.

    Files are organized into priority sub-folders matching the extraction
    layout (e.g. ``data/diagnostics/priority_1_critical/INC..._diagnostic.json``).
    """
    out_dir = Path("data/diagnostics")
    if priority_folder:
        out_dir = out_dir / priority_folder
    out_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "diagnosed_at": datetime.now(timezone.utc).isoformat(),
        "ticket_number": ticket_number,
        "priority_folder": priority_folder,
        "ci_profile": ci_profile,
        "dependency_map": dependency_map,
        "change_investigation": change_investigation,
        "similar_incident_analysis": similar_analysis,
        "root_cause_synthesis": root_causes,
    }

    out_path = out_dir / f"{ticket_number}_diagnostic.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)
    return out_path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def discover_all_extractions() -> list[tuple[str, str]]:
    """Discover all extracted tickets and their priority folders.

    Returns list of (ticket_number, priority_folder) sorted by ticket number.
    """
    base = Path("data/extractions")
    results = []
    for json_file in base.rglob("*_raw.json"):
        m = re.match(r"(INC\d+)_raw\.json", json_file.name)
        if m:
            results.append((m.group(1), json_file.parent.name))
    return sorted(results, key=lambda x: x[0])


def run_single(ticket_number: str, priority_folder: str, extraction: dict,
               quiet: bool = False):
    """Run the full 5-step diagnostic pipeline for one ticket."""
    ci_profile = build_ci_profile(extraction)
    dependency_map = build_dependency_map(extraction)
    change_investigation = investigate_changes(
        extraction, dependency_map.get("upstream_health", []))
    similar_analysis = analyze_similar_incidents(extraction)
    root_causes = synthesize_root_causes(
        extraction, ci_profile, dependency_map,
        change_investigation, similar_analysis)

    if not quiet:
        print_diagnostic_report(
            ticket_number, ci_profile, dependency_map,
            change_investigation, similar_analysis, root_causes)

    out_path = save_diagnostic_json(
        ticket_number, ci_profile, dependency_map,
        change_investigation, similar_analysis, root_causes,
        priority_folder=priority_folder)
    return out_path, root_causes


def main():
    parser = argparse.ArgumentParser(
        description="Stage 2: Run diagnostics on extracted ServiceNow incidents.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ticket", help="Single incident number (e.g. INC0000001)")
    group.add_argument("--all", action="store_true",
                       help="Run diagnostics on ALL extracted incidents")
    args = parser.parse_args()

    if args.all:
        return run_all_diagnostics()

    ticket_number = args.ticket.upper()

    # Load extraction data
    print(f"Loading extraction data for {ticket_number} ...")
    extraction, priority_folder = find_extraction(ticket_number)
    if not extraction:
        print(f"ERROR: No extraction found for {ticket_number}. "
              "Run extract_ticket.py first.")
        sys.exit(1)
    print(f"  OK — extraction data loaded (folder: {priority_folder}).")

    out_path, root_causes = run_single(ticket_number, priority_folder, extraction)
    print(f"\nDiagnostic JSON saved to: {out_path}")


def run_all_diagnostics():
    """Run diagnostics on all extracted incidents, skipping already-diagnosed."""
    all_tickets = discover_all_extractions()
    if not all_tickets:
        print("ERROR: No extractions found in data/extractions/.")
        sys.exit(1)

    # Check which already have diagnostics (by filename match in priority folders)
    diag_base = Path("data/diagnostics")
    existing = set()
    if diag_base.exists():
        for f in diag_base.rglob("*_diagnostic.json"):
            existing.add(f.stem.replace("_diagnostic", ""))

    remaining = [(t, folder) for t, folder in all_tickets if t not in existing]
    print(f"Total extractions: {len(all_tickets)}")
    print(f"Already diagnosed: {len(existing)}")
    print(f"Remaining: {len(remaining)}")
    print()

    if not remaining:
        print("All tickets already have diagnostics. Nothing to do.")
        return

    succeeded = 0
    failed = []
    for i, (ticket, folder) in enumerate(remaining, 1):
        print(f"[{i}/{len(remaining)}] {ticket} ({folder}) ... ", end="",
              flush=True)
        try:
            extraction, _ = find_extraction(ticket)
            if not extraction:
                print("SKIP (no extraction)")
                failed.append((ticket, "no extraction found"))
                continue

            _, root_causes = run_single(ticket, folder, extraction, quiet=True)
            confidence = root_causes.get("overall_confidence", "?")
            n_cand = len(root_causes.get("candidates", []))
            print(f"OK ({n_cand} candidates, confidence: {confidence})")
            succeeded += 1
        except Exception as e:
            print(f"FAILED: {e}")
            failed.append((ticket, str(e)))

    print(f"\nDone: {succeeded} succeeded, {len(failed)} failed")
    if failed:
        print("Failures:")
        for t, reason in failed:
            print(f"  {t}: {reason}")


if __name__ == "__main__":
    main()
