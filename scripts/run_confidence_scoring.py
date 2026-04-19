"""
Stage 3: Simplified Confidence Scoring — Use LLM confidence from
knowledge search results + LanceDB similarity scores to decide
whether to generate a resolution plan or escalate.

Usage:
    python scripts/run_confidence_scoring.py --ticket INC0000001
    python scripts/run_confidence_scoring.py --all
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

_SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPTS_DIR.parent
sys.path.insert(0, str(_SCRIPTS_DIR))

from run_diagnostics import find_knowledge_results, find_extraction, discover_all_extractions  # noqa: E402
from extract_ticket import _display_val  # noqa: E402

# ---------------------------------------------------------------------------
# Load thresholds config
# ---------------------------------------------------------------------------

_thresholds_cache: dict | None = None


def _load_thresholds() -> dict:
    global _thresholds_cache
    if _thresholds_cache is not None:
        return _thresholds_cache
    cfg_path = PROJECT_ROOT / "config" / "thresholds.yaml"
    with open(cfg_path, "r", encoding="utf-8") as f:
        _thresholds_cache = yaml.safe_load(f)
    return _thresholds_cache


def get_effective_thresholds(category: str, subcategory: str | None, priority: str) -> dict:
    """Look up thresholds for a given category/priority, applying adjustments."""
    cfg = _load_thresholds()
    defaults = cfg.get("defaults", {})
    high = defaults.get("high", 0.85)
    medium = defaults.get("medium", 0.65)
    category_source = "defaults"

    # Category-specific overrides
    cat_lower = category.lower().strip() if category else ""
    categories = cfg.get("categories", {})
    if cat_lower in categories:
        cat_cfg = categories[cat_lower]
        high = cat_cfg.get("high", high)
        medium = cat_cfg.get("medium", medium)
        category_source = cat_lower
        # Subcategory override
        if subcategory:
            sub_lower = subcategory.lower().strip()
            subs = cat_cfg.get("subcategories", {})
            if sub_lower in subs:
                high = subs[sub_lower].get("high", high)
                medium = subs[sub_lower].get("medium", medium)
                category_source = f"{cat_lower}/{sub_lower}"

    # Priority adjustment
    priority_adj = cfg.get("priority_adjustments", {})
    p_num = _extract_priority_number(priority)
    p_key = f"p{p_num}" if p_num else "p3"
    adjustment = priority_adj.get(p_key, 0.0)

    return {
        "high": high,
        "medium": medium,
        "priority_adjustment": adjustment,
        "effective_high": round(high + adjustment, 2),
        "effective_medium": round(medium + adjustment, 2),
        "category_source": category_source,
    }


def _extract_priority_number(priority: str) -> int | None:
    """Extract numeric priority from strings like '1 - Critical'."""
    if not priority:
        return None
    m = re.match(r"(\d+)", str(priority).strip())
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------------------
# Simplified Confidence: Use LLM confidence from Knowledge Search
# ---------------------------------------------------------------------------


def _compute_confidence_from_kb(kb_candidate: dict) -> float:
    """
    Compute composite confidence score from knowledge search candidate.
    Uses LLM-provided confidence + vector similarity score.
    """
    llm_conf = kb_candidate.get("llm_confidence", "low").lower()
    vector_score = kb_candidate.get("score", 0.0)

    if llm_conf == "high" and vector_score >= 0.6:
        return 0.85
    if llm_conf == "high" and vector_score >= 0.4:
        return 0.75
    if llm_conf == "medium" and vector_score >= 0.5:
        return 0.65
    if llm_conf == "medium" and vector_score >= 0.35:
        return 0.55
    if llm_conf == "high":
        return 0.50
    if vector_score >= 0.35:
        return 0.40
    return 0.25


def _make_decision(composite: float, eff_high: float, eff_medium: float,
                risk: dict) -> tuple[str, str | None]:
    """Make decision based on composite score."""
    if composite >= eff_high:
        return "GENERATE_PLAN", None
    if composite >= eff_medium:
        return "GENERATE_PLAN_REVIEW", None
    if composite >= 0.40:
        return "ESCALATE_TIER2", f"Score {composite:.2f} below medium threshold {eff_medium:.2f}"
    return "ESCALATE_IMMEDIATE", f"Score {composite:.2f} below minimum threshold 0.40"
    res_len = len(resolution)

    # Structural patterns with high diagnostic confidence
    if any(hypothesis.startswith(p) for p in _STRUCTURAL_PATTERNS):
        if diag_score >= 0.65:
            return _scale_in_range(0.36, 0.40, res_len, 20, 200)
        return _scale_in_range(0.28, 0.35, res_len, 20, 200)

    # KB-matched with resolution from article
    if hypothesis.startswith("kb:"):
        if diag_score >= 0.40 and res_len > 50:
            return _scale_in_range(0.20, 0.27, res_len, 50, 300)
        return _scale_in_range(0.12, 0.19, res_len, 20, 200)

    # Keyword-based patterns
    if any(hypothesis.startswith(p) for p in _KEYWORD_PATTERNS):
        return _scale_in_range(0.08, 0.15, diag_score * 100, 15, 55)

    # Description-derived fallback
    return _scale_in_range(0.00, 0.07, res_len, 20, 200)


def _scale_in_range(low: float, high: float, value: float,
                    min_val: float, max_val: float) -> float:
    """Scale value linearly within [low, high] based on value in [min_val, max_val]."""
    if max_val <= min_val:
        return low
    ratio = max(0.0, min(1.0, (value - min_val) / (max_val - min_val)))
    return round(low + ratio * (high - low), 4)


# ---------------------------------------------------------------------------
# Component B: Source Quality (0.0 – 0.30)
# ---------------------------------------------------------------------------


def _score_source_quality(candidate: dict, kb_results: dict | None) -> float:
    sources = candidate.get("sources", [])
    if not sources:
        return 0.02

    # Check source types
    has_change = any(s.startswith("CHG") for s in sources)
    has_kb = any(s.startswith("KB") for s in sources)
    has_upstream = any(s.startswith("upstream:") for s in sources)
    has_incident_history = "incident_history" in sources
    has_keyword = "keyword_pattern" in sources
    has_description = "incident_description" in sources

    # Change record with verified procedure
    if has_change:
        return 0.24

    # Upstream dependency evidence
    if has_upstream:
        return 0.22

    # KB article
    if has_kb:
        # Check if KB search has the source_type field
        source_type = "kb_article"
        if kb_results:
            for cs in kb_results.get("candidate_solutions", []):
                if cs.get("source_type"):
                    source_type = cs["source_type"]
                    break
        if source_type == "kb_article":
            return 0.20
        return 0.16

    # Past incident history
    if has_incident_history:
        return 0.15

    # Keyword pattern only
    if has_keyword:
        return 0.06

    # Description-derived
    if has_description:
        return 0.02

    return 0.04


# ---------------------------------------------------------------------------
# Component C: Historical Validation (0.0 – 0.20)
# ---------------------------------------------------------------------------


def _score_historical(diagnostic: dict) -> float:
    similar = diagnostic.get("similar_incident_analysis", {})
    same_ci = similar.get("same_ci_count", 0)
    cross_ci = similar.get("cross_ci_category_count", 0)
    pattern = similar.get("pattern_detected", False)

    if same_ci >= 1 and pattern:
        return 0.16
    if same_ci >= 1 or cross_ci >= 3:
        return 0.11
    if cross_ci >= 1:
        return 0.07
    return 0.03


# ---------------------------------------------------------------------------
# Component D: Completeness (0.0 – 0.10)
# ---------------------------------------------------------------------------

_SPECIFIC_INDICATORS = re.compile(
    r"(restart|run |check |verify |clear |renew |rotate |rollback|revert|"
    r"flush|sudo |systemctl|ipconfig|ping |nslookup|tracert|netstat)",
    re.IGNORECASE,
)


def _score_completeness(candidate: dict) -> float:
    resolution = candidate.get("resolution_path", "")
    if not resolution or len(resolution) < 30:
        return 0.02

    has_specifics = bool(_SPECIFIC_INDICATORS.search(resolution))
    has_multiple_steps = bool(
        re.search(r"[;.].*[;.]", resolution) or
        re.search(r"\d\.", resolution) or
        " then " in resolution.lower()
    )

    if has_specifics and has_multiple_steps:
        return 0.09
    if has_specifics or (has_multiple_steps and len(resolution) > 100):
        return 0.06
    if len(resolution) > 80:
        return 0.04
    return 0.02


# ---------------------------------------------------------------------------
# Risk Assessment
# ---------------------------------------------------------------------------


def assess_risk(diagnostic: dict, kb_results: dict | None,
                candidate: dict) -> dict:
    dep_map = diagnostic.get("dependency_map", {})
    downstream = dep_map.get("downstream", [])
    n_downstream = len(downstream)

    if n_downstream == 0:
        blast = "Isolated"
    elif n_downstream <= 3:
        blast = "Limited"
    else:
        blast = "Broad"

    # Reversibility
    hypothesis = candidate.get("hypothesis", "").lower()
    reversible = "YES"
    if "post-change" in hypothesis or "rollback" in candidate.get("resolution_path", "").lower():
        reversible = "YES"
    elif "configuration" in hypothesis:
        reversible = "PARTIAL"
    elif "requires investigation" in hypothesis.lower():
        reversible = "UNKNOWN"

    # Check KB candidate reversible field
    if kb_results:
        for cs in kb_results.get("candidate_solutions", []):
            r = cs.get("reversible", "")
            if r:
                reversible = r.upper()
                break

    return {
        "blast_radius": blast,
        "reversible": reversible,
        "change_window": "Open",
        "requires_human_approval": blast == "Broad",
        "requires_problem_record": False,
    }


# ---------------------------------------------------------------------------
# Simplified Score: Use Knowledge Search results only
# ---------------------------------------------------------------------------


def score_ticket(ticket_number: str, extraction: dict,
                kb_results: dict | None) -> dict:
    """Score knowledge search candidates and produce confidence assessment."""
    incident = extraction.get("incident", {})
    priority = _display_val(incident.get("priority", ""))
    category = _display_val(incident.get("category", ""))
    subcategory = _display_val(incident.get("subcategory", ""))
    priority_folder = kb_results.get("priority_folder", "") if kb_results else ""

    candidates = []
    if kb_results:
        for cs in kb_results.get("candidate_solutions", []):
            composite = _compute_confidence_from_kb(cs)
            candidates.append({
                "hypothesis": cs.get("primary_source", "Unknown"),
                "solution_summary": cs.get("solution_summary", ""),
                "resolution_steps": cs.get("resolution_steps", []),
                "llm_confidence": cs.get("llm_confidence", "low"),
                "vector_score": cs.get("score", 0.0),
                "composite_score": composite,
                "source": cs.get("primary_source", ""),
            })

    candidates.sort(key=lambda s: s["composite_score"], reverse=True)

    selected = None
    if candidates:
        top = candidates[0]
        selected = {
            "index": 0,
            "hypothesis": top["hypothesis"],
            "composite_score": top["composite_score"],
            "reason": "Highest scoring candidate from knowledge search",
        }

    thresholds = get_effective_thresholds(category, subcategory, priority)

    top_cand = candidates[0] if candidates else {}
    risk = {
        "blast_radius": "Isolated",
        "reversible": top_cand.get("reversible", "YES") if top_cand else "YES",
        "change_window": "Open",
        "requires_human_approval": False,
        "requires_problem_record": False,
    }

    cat_lower = category.lower().strip() if category else ""
    if cat_lower == "security":
        risk["requires_human_approval"] = True

    composite = selected["composite_score"] if selected else 0.0
    eff_high = thresholds["effective_high"]
    eff_medium = thresholds["effective_medium"]

    decision, escalation_reason = _make_decision(composite, eff_high, eff_medium, risk)

    if risk["blast_radius"] == "Broad" and decision == "GENERATE_PLAN":
        decision = "GENERATE_PLAN_REVIEW"
        risk["requires_human_approval"] = True

    return {
        "scored_at": datetime.now(timezone.utc).isoformat(),
        "ticket_number": ticket_number,
        "priority_folder": priority_folder,
        "priority": priority,
        "category": category,
        "candidates_scored": candidates,
        "selected_candidate": selected,
        "thresholds_applied": thresholds,
        "risk_assessment": risk,
        "decision": decision,
        "escalation_reason": escalation_reason,
        "what_would_increase_confidence": None,
    }


# ---------------------------------------------------------------------------
# Report printing
# ---------------------------------------------------------------------------


def print_confidence_report(result: dict):
    """Print formatted confidence assessment to terminal."""
    print("\n")
    print("=" * 60)
    print("       CONFIDENCE ASSESSMENT (Simplified)")
    print("=" * 60)
    print(f"  Ticket:   {result['ticket_number']}")
    print(f"  Priority: {result['priority']}")
    print(f"  Category: {result['category']}")

    for i, s in enumerate(result["candidates_scored"], 1):
        print(f"\n  SCORING — CANDIDATE {chr(64 + i)}:")
        print(f"    LLM Confidence:   {s.get('llm_confidence', '?')}")
        print(f"    Vector Score:     {s.get('vector_score', 0):.4f}")
        print(f"    {'─' * 40}")
        print(f"    COMPOSITE SCORE: {s['composite_score']:.4f} / 1.00")

    risk = result.get("risk_assessment", {})
    print(f"\n  RISK ASSESSMENT:")
    print(f"    Blast radius:  {risk.get('blast_radius', '?')}")
    print(f"    Reversible:    {risk.get('reversible', '?')}")
    print(f"    Change window: {risk.get('change_window', '?')}")

    thresholds = result.get("thresholds_applied", {})
    print(f"\n  THRESHOLDS:")
    print(f"    Category: {thresholds.get('category_source', '?')}")
    print(f"    Base:     high={thresholds.get('high', '?')}, medium={thresholds.get('medium', '?')}")
    print(f"    Priority: {thresholds.get('priority_adjustment', 0):+.2f}")
    print(f"    Effective: high={thresholds.get('effective_high', '?')}, medium={thresholds.get('effective_medium', '?')}")

    sel = result.get("selected_candidate")
    decision = result.get("decision", "?")
    print(f"\n  DECISION: {decision}")
    if sel:
        print(f"  Selected: {sel['hypothesis'][:60]}")
        print(f"  Score:    {sel['composite_score']:.4f}")

    if result.get("escalation_reason"):
        print(f"  Escalation: {result['escalation_reason']}")

    if risk.get("requires_human_approval"):
        print(f"  ⚠ REQUIRES HUMAN APPROVAL")
    if risk.get("requires_problem_record"):
        print(f"  ⚠ REQUIRES PROBLEM RECORD (recurring incidents)")

    print(f"{'=' * 60}")


# ---------------------------------------------------------------------------
# Save output
# ---------------------------------------------------------------------------


def save_confidence_json(result: dict) -> Path:
    """Save confidence scoring output JSON."""
    priority_folder = result.get("priority_folder", "")
    out_dir = PROJECT_ROOT / "data" / "confidence"
    if priority_folder:
        out_dir = out_dir / priority_folder
    out_dir.mkdir(parents=True, exist_ok=True)

    ticket = result["ticket_number"]
    out_path = out_dir / f"{ticket}_confidence.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str)
    return out_path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def run_single(ticket_number: str, priority_folder: str, quiet: bool = False):
    """Score a single ticket using knowledge search results."""
    extraction, _ = find_extraction(ticket_number)
    if not extraction:
        print(f"ERROR: No extraction found for {ticket_number}")
        return None, None

    kb_results = find_knowledge_results(ticket_number)
    if not kb_results:
        print(f"ERROR: No knowledge search results for {ticket_number}. Run run_knowledge_search.py first.")
        return None, None

    result = score_ticket(ticket_number, extraction, kb_results)

    if not quiet:
        print_confidence_report(result)

    out_path = save_confidence_json(result)
    return out_path, result


def run_all():
    """Score all extracted incidents, skipping already-scored."""
    all_tickets = discover_all_extractions()
    if not all_tickets:
        print("ERROR: No extraction files found.")
        sys.exit(1)

    print(f"Found {len(all_tickets)} extracted incidents.")
    succeeded, skipped, failed = 0, 0, 0

    for ticket_number, priority_folder in all_tickets:
        # Skip if already scored
        out_dir = PROJECT_ROOT / "data" / "confidence" / priority_folder
        out_file = out_dir / f"{ticket_number}_confidence.json"
        if out_file.exists():
            skipped += 1
            continue

        try:
            out_path, result = run_single(ticket_number, priority_folder, quiet=True)
            if result:
                decision = result.get("decision", "?")
                score = result.get("selected_candidate", {}).get("composite_score", 0)
                print(f"  OK  {ticket_number}  score={score:.4f}  decision={decision}")
                succeeded += 1
            else:
                print(f"  SKIP {ticket_number}  (missing data)")
                skipped += 1
        except Exception as e:
            print(f"  FAIL {ticket_number}: {e}")
            failed += 1

    print(f"\nDone: {succeeded} scored, {skipped} skipped, {failed} failed.")


def main():
    parser = argparse.ArgumentParser(
        description="Stage 4: Confidence scoring for diagnostic candidates.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ticket", help="Single incident number (e.g. INC0000001)")
    group.add_argument("--all", action="store_true",
                       help="Score ALL diagnosed incidents")
    args = parser.parse_args()

    if args.all:
        return run_all()

    ticket_number = args.ticket.upper()
    out_path, result = run_single(ticket_number, "")
    if out_path:
        print(f"\nConfidence JSON saved to: {out_path}")


if __name__ == "__main__":
    main()
