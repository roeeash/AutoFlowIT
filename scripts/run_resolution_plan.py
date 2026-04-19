"""
Stage 5: Resolution Plan — Generate step-by-step resolution plans for
plan-eligible tickets, or escalation documents for low-confidence tickets.

Usage:
    python scripts/run_resolution_plan.py --ticket INC0000001
    python scripts/run_resolution_plan.py --all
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

_SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPTS_DIR.parent
sys.path.insert(0, str(_SCRIPTS_DIR))

from run_diagnostics import (  # noqa: E402
    discover_all_extractions,
    find_extraction,
    find_knowledge_results,
)
from extract_ticket import _display_val  # noqa: E402

# ---------------------------------------------------------------------------
# Find confidence JSON
# ---------------------------------------------------------------------------


def find_confidence(ticket_number: str) -> dict | None:
    """Load Stage 4 confidence scoring JSON for a ticket."""
    base = PROJECT_ROOT / "data" / "confidence"
    for json_file in base.rglob(f"{ticket_number}_confidence.json"):
        with open(json_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


# ---------------------------------------------------------------------------
# Access derivation
# ---------------------------------------------------------------------------

_CI_CLASS_ACCESS = {
    "server": "SSH/RDP access to the server",
    "linux server": "SSH access to the server",
    "windows server": "RDP access to the server",
    "application": "Admin console access to the application",
    "network device": "Network management console access",
    "switch": "Network management console access",
    "router": "Network management console access",
    "firewall": "Firewall management console access",
    "software": "Application admin access",
    "database": "Database admin access",
}


def _derive_access(ci_profile: dict) -> str:
    ci_class = ci_profile.get("ci_class", "").lower()
    for key, access in _CI_CLASS_ACCESS.items():
        if key in ci_class:
            return access
    return "Appropriate access to the affected CI"


# ---------------------------------------------------------------------------
# Backup derivation
# ---------------------------------------------------------------------------


def _derive_backup(hypothesis: str) -> str:
    h = hypothesis.lower()
    if "configuration" in h or "drift" in h:
        return "Backup current configuration before making changes"
    if "post-change" in h or "rollback" in h:
        return "N/A — rollback restores previous state"
    if "certificate" in h or "credential" in h:
        return "Export current certificate/credential before renewal"
    return "Document current state before making changes"


# ---------------------------------------------------------------------------
# Notification derivation
# ---------------------------------------------------------------------------


def _derive_notification(blast_radius: str, ci_profile: dict,
                         downstream: list) -> str:
    if blast_radius == "Broad":
        names = [d.get("ci_name", "?") for d in downstream[:5]]
        return f"Notify downstream teams: {', '.join(names)}"
    if blast_radius == "Limited":
        owner = ci_profile.get("ci_owner", "")
        if owner and owner != "[not provided]":
            return f"Notify CI owner: {owner}"
        return "Notify CI owner before proceeding"
    return "N/A — isolated impact"


# ---------------------------------------------------------------------------
# Resolution steps parsing
# ---------------------------------------------------------------------------


def _parse_resolution_steps(resolution_path: str, sources: list) -> list[dict]:
    """Split resolution_path into numbered steps."""
    if not resolution_path or len(resolution_path) < 10:
        return [{
            "step": 1,
            "title": "Investigate the reported issue",
            "action": "Review the incident details and engage the CI owner for manual investigation",
            "expected": "Root cause identified and documented",
            "source": sources[0] if sources else "manual_investigation",
        }]

    # Check if already has structured steps (from LLM enhancement)
    if "Step 1:" in resolution_path or "step 1:" in resolution_path.lower():
        steps = []
        source = sources[0] if sources else "diagnostic_analysis"
        
        # Split on "Step N:" pattern
        step_parts = re.split(r'(?i)(Step\s*\d+[:\.]?\s*)', resolution_path)
        # First part is intro, skip it
        for i in range(1, len(step_parts), 2):
            step_label = step_parts[i] if i < len(step_parts) else ""
            step_content = step_parts[i+1] if i+1 < len(step_parts) else ""
            if step_content.strip():
                content = step_content.strip()
                # Generate title from first part of content
                title = content[:60] + ("..." if len(content) > 60 else "")
                action = _make_actionable(content)
                steps.append({
                    "step": len(steps) + 1,
                    "title": title,
                    "action": action,
                    "expected": "Step completed successfully — verify before proceeding",
                    "source": source,
                })
        
        if steps:
            return steps[:5]  # Limit to 5 steps
    
    # Fallback: split on sentence boundaries
    sentences = re.split(r'(?<=[.;!])\s+', resolution_path.strip())
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 5]

    if not sentences:
        sentences = [resolution_path.strip()]

    steps = []
    source = sources[0] if sources else "diagnostic_analysis"

    for i, sentence in enumerate(sentences[:5], 1):
        raw_text = sentence.rstrip(".")
        title = raw_text[:60] + ("..." if len(raw_text) > 60 else "")
        action = _make_actionable(raw_text)

        steps.append({
            "step": i,
            "title": title,
            "action": action,
            "expected": "Step completed successfully — verify before proceeding",
            "source": source,
        })

    return steps


def _build_steps_from_structure(structured_steps: list, sources: list) -> list[dict]:
    """Convert KB structured steps directly to plan format, preserving LLM output."""
    source = sources[0] if sources else "kb_article"
    steps = []
    for i, s in enumerate(structured_steps[:5]):
        if not isinstance(s, dict):
            continue
        action = s.get("action", "")
        if not action or not action.strip():
            continue
        action = action.strip()
        steps.append({
            "step": s.get("step", i + 1),
            "title": action[:60] + ("..." if len(action) > 60 else ""),
            "action": action,
            "expected": s.get("expected", "Step completed successfully — verify before proceeding"),
            "source": source,
        })
    return steps


def _make_actionable(text: str) -> str:
    """Transform raw text into an actionable instruction."""
    text = text.strip()
    if not text:
        return "Investigate and document the current state"
    
    text_lower = text.lower()
    
    # If already imperative, clean it up
    if text_lower.startswith(("verify", "check", "run", "restart", "clear", "update", 
                              "restore", "remove", "install", "configure", "apply", 
                              "revert", "backup", "ensure", "confirm", "test")):
        return text.rstrip(".")
    
    # If describing a problem/state, convert to action
    if any(kw in text_lower for kw in ["is down", "is offline", "is not", "failed", 
                                        "error", "outage", "issue", "crash", "expired"]):
        return f"Investigate and resolve: {text}"
    
    # If describing a time/event, convert to action
    if any(kw in text_lower for kw in ["started", "began", "occurred", "at ", "around"]):
        return f"Verify current status and monitor: {text}"
    
    # If describing resolution steps, add action verb
    if len(text) < 100:
        return f"Execute: {text}"
    
    # Default: wrap as investigation
    return f"Investigate: {text[:200]}" if len(text) > 200 else f"Investigate: {text}"


# ---------------------------------------------------------------------------
# Verification checks
# ---------------------------------------------------------------------------


def _build_verification(incident: dict, ci_profile: dict,
                        hypothesis: str) -> list[dict]:
    checks = []
    short_desc = _display_val(incident.get("short_description", ""))
    ci_name = ci_profile.get("ci_name", "the affected CI")

    # Always: reproduce the original issue
    checks.append({
        "check": "End-to-end validation",
        "how": f"Reproduce the originally reported issue: {short_desc}",
        "expected_result": "The reported issue no longer occurs",
    })

    # Hypothesis-specific checks
    h = hypothesis.lower()
    if "certificate" in h or "credential" in h:
        checks.append({
            "check": "Certificate/credential validity",
            "how": f"Verify certificate expiry date or credential status on {ci_name}",
            "expected_result": "Certificate is valid and not expired; credentials authenticate successfully",
        })
    elif "network" in h or "firewall" in h or "connectivity" in h:
        checks.append({
            "check": "Network connectivity",
            "how": f"Test connectivity to {ci_name} from affected endpoints",
            "expected_result": "All required ports are reachable and responding",
        })
    elif "resource" in h or "performance" in h:
        checks.append({
            "check": "Resource utilization",
            "how": f"Check CPU, memory, and disk utilization on {ci_name}",
            "expected_result": "All metrics within normal operating thresholds",
        })
    elif "post-change" in h or "rollback" in h:
        checks.append({
            "check": "Post-rollback validation",
            "how": "Verify the rolled-back configuration matches the previous known-good state",
            "expected_result": "Configuration matches pre-change baseline",
        })
    else:
        checks.append({
            "check": "Service health",
            "how": f"Verify {ci_name} is operational and responding normally",
            "expected_result": "Service is running and processing requests without errors",
        })

    return checks


# ---------------------------------------------------------------------------
# Rollback derivation
# ---------------------------------------------------------------------------


def _build_rollback(hypothesis: str, sources: list,
                    risk: dict) -> dict:
    h = hypothesis.lower()
    reversible = risk.get("reversible", "UNKNOWN")

    if reversible == "NO":
        return {
            "available": False,
            "steps": [
                "This procedure cannot be rolled back automatically.",
                "Contact CI owner for manual rollback assistance.",
                "Document all changes made before escalating.",
            ],
        }

    steps = []
    if "post-change" in h or "rollback" in h:
        chg_sources = [s for s in sources if s.startswith("CHG")]
        if chg_sources:
            steps.append(f"Follow rollback procedure documented in {', '.join(chg_sources)}")
        else:
            steps.append("Revert to the pre-change configuration using the documented rollback plan")
        steps.append("Verify service is restored to pre-change state")
    elif "certificate" in h or "credential" in h:
        steps.append("Restore the previous certificate/credential from backup")
        steps.append("Restart affected services to load the previous certificate")
    elif "configuration" in h:
        steps.append("Restore configuration from backup taken in prerequisites")
        steps.append("Restart affected services with the restored configuration")
    else:
        steps.append("Undo the changes made during resolution steps")
        steps.append("Verify the CI returns to its previous operational state")

    steps.append("Verify rollback was successful by repeating verification checks")

    return {
        "available": True,
        "steps": steps,
    }


# ---------------------------------------------------------------------------
# Risk level derivation
# ---------------------------------------------------------------------------


def _derive_risk_level(risk: dict) -> str:
    blast = risk.get("blast_radius", "Isolated")
    reversible = risk.get("reversible", "YES")

    if blast == "Broad" or reversible == "NO":
        return "High"
    if blast == "Limited" or reversible == "PARTIAL":
        return "Medium"
    return "Low"


# ---------------------------------------------------------------------------
# Source references
# ---------------------------------------------------------------------------


def _build_source_references(candidate: dict, kb_results: dict | None,
                             diagnostic: dict) -> list[dict]:
    refs = []
    seen = set()

    # From candidate sources
    for source in candidate.get("sources", []):
        if source in seen or source in ("keyword_pattern", "incident_description", "incident_history"):
            continue
        seen.add(source)
        ref = {"id": source, "type": "unknown", "relevance": None}
        if source.startswith("KB"):
            ref["type"] = "kb_article"
        elif source.startswith("CHG"):
            ref["type"] = "change_record"
        elif source.startswith("upstream:"):
            ref["type"] = "dependency"
        refs.append(ref)

    # Enrich KB sources with scores from search results
    if kb_results:
        for cs in kb_results.get("candidate_solutions", []):
            primary = cs.get("primary_source", "")
            kb_id = primary.split("—")[0].split("–")[0].strip()
            for ref in refs:
                if ref["id"] == kb_id:
                    ref["relevance"] = cs.get("score")

    return refs


# ---------------------------------------------------------------------------
# Generate resolution plan
# ---------------------------------------------------------------------------


def generate_plan(ticket_number: str, confidence: dict,
                  diagnostic: dict, extraction: dict,
                  kb_results: dict | None) -> dict:
    """Generate a full resolution plan or escalation document."""
    decision = confidence.get("decision", "ESCALATE_IMMEDIATE")
    selected = confidence.get("selected_candidate", {})
    composite_score = selected.get("composite_score", 0)
    risk = confidence.get("risk_assessment", {})
    priority_folder = confidence.get("priority_folder", "")
    incident = extraction.get("incident", {})
    ci_profile = diagnostic.get("ci_profile", {})
    dep_map = diagnostic.get("dependency_map", {})

    # Find the full candidate from confidence scoring (simplified pipeline)
    confidence_candidates = confidence.get("candidates_scored", [])
    kb_candidate = confidence_candidates[0] if confidence_candidates else {}

    # Fallback to diagnostic candidates (legacy)
    diagnostic_candidates = diagnostic.get("root_cause_synthesis", {}).get("candidates", [])
    top_candidate = diagnostic_candidates[0] if diagnostic_candidates else {}

    is_plan_eligible = decision in ("GENERATE_PLAN", "GENERATE_PLAN_REVIEW")

    if not is_plan_eligible:
        return _generate_escalation(
            ticket_number, priority_folder, confidence, diagnostic, composite_score)

    # Use KB candidate from confidence scoring if available
    if kb_candidate and kb_candidate.get("resolution_steps"):
        hypothesis = kb_candidate.get("hypothesis", "Unknown")
        resolution_path = kb_candidate.get("solution_summary", "")
        sources = [kb_candidate.get("source", "")]
    else:
        hypothesis = top_candidate.get("hypothesis", "Unknown")
        resolution_path = top_candidate.get("resolution_path", "")
        sources = top_candidate.get("sources", [])

    risk_level = _derive_risk_level(risk)
    downstream = dep_map.get("downstream", [])

    # Build plan sections
    summary = {
        "root_cause": hypothesis,
        "resolution_approach": _first_sentence(resolution_path),
        "risk_level": risk_level,
        "reversible": risk.get("reversible", "UNKNOWN"),
    }

    prerequisites = {
        "access": _derive_access(ci_profile),
        "backup": _derive_backup(hypothesis),
        "notification": _derive_notification(
            risk.get("blast_radius", "Isolated"), ci_profile, downstream),
        "change_window": risk.get("change_window", "Open"),
        "blast_radius_cis": [d.get("ci_name", "?") for d in downstream],
    }

    # Prefer structured steps from KB candidate (simplified pipeline) or diagnostic
    kb_structured = kb_candidate.get("resolution_steps", []) if kb_candidate else []
    if isinstance(kb_structured, list) and kb_structured:
        resolution_steps = _build_steps_from_structure(kb_structured, sources)
    else:
        structured = top_candidate.get("resolution_steps", [])
        if isinstance(structured, list) and structured:
            resolution_steps = _build_steps_from_structure(structured, sources)
        else:
            resolution_steps = []
    if not resolution_steps:
        resolution_steps = _parse_resolution_steps(resolution_path, sources)

    verification = _build_verification(incident, ci_profile, hypothesis)

    closure = {
        "requires_problem_record": risk.get("requires_problem_record", False),
        "knowledge_gap_flag": not any(s.startswith("KB") for s in sources),
        "notify_users": _display_val(incident.get("impact", "")).startswith("1"),
    }

    rollback = _build_rollback(hypothesis, sources, risk)

    # Use KB candidate for source references (simplified pipeline)
    if kb_candidate and kb_candidate.get("source"):
        source_ref_kb = {"id": kb_candidate.get("source", "").split("—")[0].strip(), "type": "kb_article", "relevance": kb_candidate.get("composite_score")}
        source_references = [source_ref_kb]
    else:
        source_references = _build_source_references(top_candidate, kb_results, diagnostic)

    plan = {
        "summary": summary,
        "prerequisites": prerequisites,
        "resolution_steps": resolution_steps,
        "verification": verification,
        "closure": closure,
        "rollback": rollback,
    }

    # Render plan text
    plan_text = _render_plan_text(ticket_number, composite_score,
                                 _display_val(incident.get("category", "")),
                                 plan, source_references)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ticket_number": ticket_number,
        "priority_folder": priority_folder,
        "type": "resolution_plan",
        "confidence_score": composite_score,
        "decision": decision,
        "plan": plan,
        "plan_text": plan_text,
        "source_references": source_references,
    }


def _generate_escalation(ticket_number: str, priority_folder: str,
                         confidence: dict, diagnostic: dict,
                         composite_score: float) -> dict:
    """Generate an escalation document for low-confidence tickets."""
    decision = confidence.get("decision", "ESCALATE_IMMEDIATE")
    tier = "Immediate" if decision == "ESCALATE_IMMEDIATE" else "Tier 2"

    candidates = diagnostic.get("root_cause_synthesis", {}).get("candidates", [])
    top = candidates[0] if candidates else {}

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ticket_number": ticket_number,
        "priority_folder": priority_folder,
        "type": "escalation",
        "confidence_score": composite_score,
        "decision": decision,
        "escalation": {
            "tier": tier,
            "reason": confidence.get("escalation_reason", "Low confidence score"),
            "diagnostic_summary": {
                "top_hypothesis": top.get("hypothesis", "No hypothesis"),
                "evidence": top.get("evidence", ""),
                "diagnostic_confidence": diagnostic.get(
                    "root_cause_synthesis", {}).get("overall_confidence", "Low"),
            },
            "what_would_increase_confidence": confidence.get(
                "what_would_increase_confidence", ""),
            "recommended_next_action": _recommend_next_action(diagnostic, confidence),
        },
        "plan": None,
        "plan_text": None,
        "source_references": [],
    }


def _recommend_next_action(diagnostic: dict, confidence: dict) -> str:
    ci = diagnostic.get("ci_profile", {})
    if ci.get("_gap"):
        return "Link a CI in CMDB and re-run diagnostics to enable dependency analysis"
    similar = diagnostic.get("similar_incident_analysis", {})
    if similar.get("same_ci_count", 0) == 0:
        ci_name = ci.get("ci_name", "the affected CI")
        return f"Investigate {ci_name} manually — no historical precedent found"
    return "Assign to resolver group for manual investigation with diagnostic findings attached"


def _first_sentence(text: str) -> str:
    if not text:
        return "Investigate and resolve the reported issue"
    dot = text.find(". ")
    if dot > 10:
        return text[:dot + 1]
    if len(text) > 150:
        return text[:150] + "..."
    return text


# ---------------------------------------------------------------------------
# Plan text rendering
# ---------------------------------------------------------------------------


def _render_plan_text(ticket: str, score: float, category: str,
                      plan: dict, source_refs: list) -> str:
    s = plan["summary"]
    p = plan["prerequisites"]
    lines = [
        "━" * 50,
        f"IT RESOLUTION PLAN — {ticket}",
        "Generated by: IT Resolution Agent",
        f"Confidence: {score:.2f} | Category: {category}",
        "━" * 50,
        "",
        "SUMMARY",
        f"Root cause:          {s['root_cause']}",
        f"Resolution approach: {s['resolution_approach']}",
        f"Risk level:          {s['risk_level']}",
        f"Reversible:          {s['reversible']}",
        "",
        "━" * 50,
        "SECTION 1: PREREQUISITES",
        "━" * 50,
        "",
        f"□ Access:        {p['access']}",
        f"□ Backup:        {p['backup']}",
        f"□ Notification:  {p['notification']}",
        f"□ Change window: {p['change_window']}",
    ]

    if p["blast_radius_cis"]:
        lines.append(f"□ Blast radius:  {', '.join(p['blast_radius_cis'])}")
    else:
        lines.append("□ Blast radius:  Isolated — no downstream impact")

    lines += [
        "",
        "━" * 50,
        "SECTION 2: RESOLUTION STEPS",
        "━" * 50,
        "",
    ]

    for step in plan["resolution_steps"]:
        lines.append(f"STEP {step['step']} — {step['title']}")
        lines.append(f"  Action:    {step['action']}")
        lines.append(f"  Expected:  {step['expected']}")
        lines.append(f"  [Source: {step['source']}]")
        lines.append("")

    lines += [
        "━" * 50,
        "SECTION 3: VERIFICATION",
        "━" * 50,
        "",
    ]

    for check in plan["verification"]:
        lines.append(f"□ CHECK: {check['check']}")
        lines.append(f"  How to check:    {check['how']}")
        lines.append(f"  Expected result: {check['expected_result']}")
        lines.append("")

    lines.append("If all checks pass → proceed to Section 4")
    lines.append("If any check fails → proceed to Section 5 and escalate")

    closure = plan["closure"]
    lines += [
        "",
        "━" * 50,
        "SECTION 4: CLOSURE",
        "━" * 50,
        "",
        "□ Update ticket resolution notes: document what was done, found, and changed",
        f"□ Create problem record for recurring incident: {'YES' if closure['requires_problem_record'] else 'NO'}",
        f"□ Flag knowledge base gap for new runbook: {'YES' if closure['knowledge_gap_flag'] else 'NO'}",
        f"□ Notify affected users: {'YES' if closure['notify_users'] else 'NO'}",
    ]

    rb = plan["rollback"]
    lines += [
        "",
        "━" * 50,
        "SECTION 5: ROLLBACK",
        "━" * 50,
        "",
    ]
    if rb["available"]:
        for i, step in enumerate(rb["steps"], 1):
            lines.append(f"STEP R{i} — {step}")
    else:
        lines.append("⚠ This procedure cannot be rolled back automatically.")
        for step in rb["steps"]:
            lines.append(f"  {step}")

    if source_refs:
        lines += [
            "",
            "━" * 50,
            "SOURCE REFERENCES",
            "━" * 50,
            "",
        ]
        for i, ref in enumerate(source_refs, 1):
            rel = f" — Relevance: {ref['relevance']:.2f}" if ref.get("relevance") else ""
            lines.append(f"[{i}] {ref['id']} — Type: {ref['type']}{rel}")

    lines.append("")
    lines.append("━" * 50)

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Report printing
# ---------------------------------------------------------------------------


def print_resolution_report(result: dict):
    """Print the resolution plan or escalation to terminal."""
    print("\n")
    print("=" * 60)
    rtype = result.get("type", "unknown")
    if rtype == "resolution_plan":
        print("       RESOLUTION PLAN")
    else:
        print("       ESCALATION DOCUMENT")
    print("=" * 60)
    print(f"  Ticket:     {result['ticket_number']}")
    print(f"  Type:       {rtype}")
    print(f"  Decision:   {result['decision']}")
    print(f"  Score:      {result.get('confidence_score', 0):.4f}")

    if rtype == "resolution_plan" and result.get("plan_text"):
        print()
        print(result["plan_text"])
    elif rtype == "escalation":
        esc = result.get("escalation", {})
        print(f"\n  Escalation tier: {esc.get('tier', '?')}")
        print(f"  Reason: {esc.get('reason', '?')}")
        ds = esc.get("diagnostic_summary", {})
        print(f"  Top hypothesis: {ds.get('top_hypothesis', '?')}")
        print(f"  Evidence: {ds.get('evidence', '?')}")
        print(f"  Recommended: {esc.get('recommended_next_action', '?')}")
        if esc.get("what_would_increase_confidence"):
            print(f"  Increase confidence: {esc['what_would_increase_confidence']}")

    print(f"{'=' * 60}")


# ---------------------------------------------------------------------------
# Save output
# ---------------------------------------------------------------------------


def save_resolution_json(result: dict) -> Path:
    """Save resolution plan / escalation output JSON."""
    priority_folder = result.get("priority_folder", "")
    out_dir = PROJECT_ROOT / "data" / "resolution_plans"
    if priority_folder:
        out_dir = out_dir / priority_folder
    out_dir.mkdir(parents=True, exist_ok=True)

    ticket = result["ticket_number"]
    out_path = out_dir / f"{ticket}_resolution.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str)
    return out_path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def run_single(ticket_number: str, priority_folder: str, quiet: bool = False):
    """Generate resolution plan for a single ticket."""
    confidence = find_confidence(ticket_number)
    if not confidence:
        print(f"ERROR: No confidence scoring found for {ticket_number}. "
              "Run run_confidence_scoring.py first.")
        return None, None

    extraction, _ = find_extraction(ticket_number)
    if not extraction:
        print(f"ERROR: No extraction found for {ticket_number}.")
        return None, None

    kb_results = find_knowledge_results(ticket_number)

    diagnostic = {"ci_profile": {}, "dependency_map": {}, "priority_folder": confidence.get("priority_folder", "")}

    result = generate_plan(ticket_number, confidence, diagnostic, extraction, kb_results)

    if not quiet:
        print_resolution_report(result)

    out_path = save_resolution_json(result)
    return out_path, result


def run_all():
    """Generate resolution plans for all scored incidents, skipping already-processed."""
    all_tickets = discover_all_extractions()
    if not all_tickets:
        print("ERROR: No extraction files found.")
        sys.exit(1)

    print(f"Found {len(all_tickets)} extracted incidents.")
    succeeded, skipped, failed = 0, 0, 0
    plans, escalations = 0, 0

    for ticket_number, priority_folder in all_tickets:
        # Skip if already processed
        out_dir = PROJECT_ROOT / "data" / "resolution_plans" / priority_folder
        out_file = out_dir / f"{ticket_number}_resolution.json"
        if out_file.exists():
            skipped += 1
            continue

        # Skip if no confidence scoring
        conf_dir = PROJECT_ROOT / "data" / "confidence" / priority_folder
        conf_file = conf_dir / f"{ticket_number}_confidence.json"
        if not conf_file.exists():
            print(f"  SKIP {ticket_number}  (no confidence scoring)")
            skipped += 1
            continue

        try:
            out_path, result = run_single(ticket_number, priority_folder, quiet=True)
            if result:
                rtype = result.get("type", "?")
                score = result.get("confidence_score", 0)
                decision = result.get("decision", "?")
                if rtype == "resolution_plan":
                    plans += 1
                else:
                    escalations += 1
                print(f"  OK  {ticket_number}  type={rtype:<16s}  "
                      f"score={score:.4f}  decision={decision}")
                succeeded += 1
            else:
                print(f"  SKIP {ticket_number}  (missing data)")
                skipped += 1
        except Exception as e:
            print(f"  FAIL {ticket_number}: {e}")
            failed += 1

    print(f"\nDone: {succeeded} processed ({plans} plans, {escalations} escalations), "
          f"{skipped} skipped, {failed} failed.")


def main():
    parser = argparse.ArgumentParser(
        description="Stage 5: Generate resolution plans or escalation documents.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ticket", help="Single incident number (e.g. INC0000001)")
    group.add_argument("--all", action="store_true",
                       help="Generate plans for ALL scored incidents")
    args = parser.parse_args()

    if args.all:
        return run_all()

    ticket_number = args.ticket.upper()
    out_path, result = run_single(ticket_number, "")
    if out_path:
        print(f"\nResolution JSON saved to: {out_path}")


if __name__ == "__main__":
    main()
