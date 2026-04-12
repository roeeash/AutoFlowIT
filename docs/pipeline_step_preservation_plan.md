# Plan: Preserve LLM Resolution Steps Through Pipeline

## Overview

This document describes the problem where AI-generated resolution steps from Knowledge Search are lost when they reach the Resolution Plan stage, and provides a detailed fix plan to preserve them throughout the pipeline.

---

## Problem Statement

The perfect actionable steps created by OpenRouter LLM in Knowledge Search are being corrupted when they reach the Resolution Plan stage.

### Example of the Problem

**Knowledge Search Output (Perfect):**
```json
{
  "resolution_steps": [
    {
      "step": 1,
      "action": "Check the Zoho Service Status page or dashboard for any ongoing incidents affecting Sales Force Automation.",
      "expected": "Status should show Operational or any relevant alerts."
    },
    {
      "step": 2,
      "action": "Ping the west coast data center endpoint or run a simple API call (e.g., GET /sales/api/v1/data?region=west) to confirm connectivity and receive a 200 OK response.",
      "expected": "Successful response indicating the service is reachable."
    }
  ]
}
```

**Resolution Plan Output (Ruined):**
```json
{
  "resolution_steps": [
    {
      "step": 1,
      "title": "Step 1: Check the Zoho Service Status page or dashboard for ...",
      "action": "Investigate: Step 1: Check the Zoho Service Status page or dashboard for any ongoing incidents affecting Sales Force Automation.;",
      "expected": "Step completed successfully — verify before proceeding",
      "source": "KB0000001"
    }
  ]
}
```

**Differences:**
1. `action` has unwanted "Investigate:" prefix added
2. `expected` field is generic "verify before proceeding" instead of specific "Status should show Operational..."
3. `title` incorrectly includes "Step N:" prefix

---

## Data Flow Analysis

### Current Pipeline Flow

```
[KNOWLEDGE SEARCH]
    │
    ├─ KB Search runs semantic search
    ├─ For each candidate, calls OpenRouter LLM
    ├─ LLM returns structured steps with "action" + "expected"
    └─ candidate_solutions[i] = {
        "resolution_steps": [
          {"step": 1, "action": "...", "expected": "..."}
        ]
      }

[DIAGNOSTICS]
    │
    ├─ Reads KB search results
    ├─ _extract_resolution_path(kb_candidate)
    │   ├─ Gets resolution_steps from KB candidate
    │   ├─ Converts to text string: "Step 1: action1; Step 2: action2"
    │   └─ Loses "expected" field
    └─ root_cause_synthesis.candidates[i] = {
        "resolution_path": "Step 1: action1; Step 2: action2"
      }

[RESOLUTION PLAN]
    │
    ├─ Reads diagnostic candidates
    ├─ _parse_resolution_steps(resolution_path)
    │   ├─ Parses text back to steps
    │   ├─ For each sentence, calls _make_actionable()
    │   │   └─ _make_actionable("Step 1: Check...")
    │   │       └─ Returns "Investigate: Step 1: Check..." (BUG!)
    │   └─ Returns steps with generic "expected"
    └─ plan.resolution_steps = corrupted steps
```

---

## Root Cause

### Location: `scripts/run_resolution_plan.py`

**Function 1:** `_parse_resolution_steps()` (lines 113-174)
- Receives text string `resolution_path` from diagnostics
- Splits on "Step N:" pattern or sentences
- Calls `_make_actionable()` for each step

**Function 2:** `_make_actionable()` (lines 177-205)
- Intended to transform raw text to actionable instruction
- Broken logic flow:

```python
def _make_actionable(text: str) -> str:
    text = text.strip()
    text_lower = text.lower()
    
    # Line 186-189: Check if starts with imperative verb
    if text_lower.startswith(("verify", "check", "run", ...)):
        return text.rstrip(".")  # This should work
    
    # Line 201-202: Default case - if text < 100 chars
    if len(text) < 100:
        return f"Execute: {text}"
    
    # Line 204-205: Default case - wraps in "Investigate:"
    return f"Investigate: {text[:200]}"
```

**The Bug:**
- Input from diagnostics: "Step 1: Check the Zoho Service Status page..."
- text_lower starts with "step", NOT an imperative verb
- Length > 100 chars, so falls to line 204-205
- Returns: "Investigate: Step 1: Check the Zoho..."

---

## Fix Plan: Pass Structured Steps Through Pipeline

### Overview

Modify the pipeline to preserve structured `resolution_steps` from Knowledge Search → Diagnostics → Resolution Plan without converting to text string.

### Step 1: Modify `scripts/run_diagnostics.py`

**Location:** Function `build_root_cause_candidates()` (around lines 620-650)

**Current Code:**
```python
def _extract_resolution_path(kb_candidate: dict) -> str:
    # ... converts structured steps to text string
    return "; ".join([f"Step {s.get('step', i+1)}: {s.get('action', '')}" ...])
```

**Required Change:** Also preserve structured steps in diagnostic candidate:

```python
# In build_root_cause_candidates() function, after _extract_resolution_path():
candidate = {
    "hypothesis": hypothesis,
    "confidence_score": score,
    "evidence": evidence,
    "resolution_path": resolution_text,  # Keep for backwards compatibility
    "resolution_steps": kb_candidate.get("resolution_steps", []),  # NEW: preserve structured
    "sources": sources,
    "confidence": "MEDIUM"
}
```

**File to edit:** `scripts/run_diagnostics.py`
**Approximate lines:** 620-650 (in `build_root_cause_candidates()`)

---

### Step 2: Modify `scripts/run_resolution_plan.py`

**Location:** Function `generate_plan()` (around lines 375-420)

**Required Changes:**

1. Add new helper function at top of file (around line 110):
```python
def _build_steps_from_structure(structured_steps: list, sources: list) -> list:
    """Convert KB search structured steps directly to plan steps.
    
    This preserves the exact LLM-generated actions and expected results.
    """
    if not structured_steps:
        return None
    
    source = sources[0] if sources else "kb_article"
    return [
        {
            "step": s.get("step", i+1),
            "title": s.get("action", "")[:60] + ("..." if len(s.get("action", "")) > 60 else ""),
            "action": s.get("action", ""),
            "expected": s.get("expected", "Step completed successfully — verify before proceeding"),
            "source": source
        }
        for i, s in enumerate(structured_steps[:5])
    ]
```

2. Modify `generate_plan()` to check for structured steps first (around line 380):

```python
def generate_plan():
    # ... existing code ...
    
    # Find the full candidate from diagnostic
    candidates = diagnostic.get("root_cause_synthesis", {}).get("candidates", [])
    top_candidate = candidates[0] if candidates else {}
    
    # NEW: Check for structured resolution_steps FIRST
    structured_steps = top_candidate.get("resolution_steps", [])
    if structured_steps:
        resolution_steps = _build_steps_from_structure(structured_steps, sources)
        if resolution_steps:
            return _generate_plan_from_steps(...)  # Use structured steps
    
    # Fallback: Use text parsing (existing code)
    resolution_path = top_candidate.get("resolution_path", "")
    resolution_steps = _parse_resolution_steps(resolution_path, sources)
    # ... rest of function
```

**File to edit:** `scripts/run_resolution_plan.py`
**Approximate lines:** 
- Add helper: ~110 (after `_parse_resolution_steps`)
- Modify: ~380-420 (in `generate_plan()`)

---

### Step 3: Verify the Fix

After implementing, run the full pipeline:

```bash
python scripts/run_knowledge_search.py --ticket INC0000007
python scripts/run_diagnostics.py --ticket INC0000007
python scripts/run_resolution_plan.py --ticket INC0000007
```

Then verify the output in `data/resolution_plans/priority_1_critical/INC0000007_resolution.json`:

```json
{
  "plan": {
    "resolution_steps": [
      {
        "step": 1,
        "title": "Check the Zoho Service Status page...",
        "action": "Check the Zoho Service Status page or dashboard for any ongoing incidents affecting Sales Force Automation.",
        "expected": "Status should show Operational or any relevant alerts.",
        "source": "KB0000001"
      },
      {
        "step": 2,
        "title": "Ping the west coast data center endpoint...",
        "action": "Ping the west coast data center endpoint or run a simple API call (e.g., GET /sales/api/v1/data?region=west) to confirm connectivity and receive a 200 OK response.",
        "expected": "Successful response indicating the service is reachable.",
        "source": "KB0000001"
      }
    ]
  }
}
```

**Success Criteria:**
1. `action` field has no "Investigate:" prefix
2. `expected` field preserves LLM-specific text
3. `title` field is clean (no "Step N:" prefix)

---

## Testing Plan

### Test Tickets

Run verification on multiple tickets:

| Ticket | Description | Expected Result |
|--------|------------|--------------|
| INC0000007 | SFA West Coast Data | 4 actionable steps |
| INC0000005 | CPU High | 3 actionable steps |
| INC0000008 | Printer/Toner | 2 steps (may have KB mismatch) |
| INC0000013 | Email Slow | 5 actionable steps |

### Verification Commands

```bash
# Run pipeline for each test ticket
python scripts/run_knowledge_search.py --ticket <TICKET>
python scripts/run_diagnostics.py --ticket <TICKET>
python scripts/run_resolution_plan.py --ticket <TICKET>

# Check output
type data\resolution_plans\priority_1_critical\<TICKET>_resolution.json
```

### Quality Checks

For each ticket, verify:
- [ ] `resolution_steps` count matches KB search (not just 1-2 generic steps)
- [ ] Each `action` starts with imperative verb (Check, Run, Configure, etc.)
- [ ] Each `expected` is specific (not generic "verify before proceeding")
- [ ] No "Investigate:" prefix in any action

---

## Summary of Changes

| File | Function | Change | Lines |
|------|----------|-------|-------|
| `run_diagnostics.py` | `build_root_cause_candidates()` | Add `resolution_steps` to candidate dict | ~620-650 |
| `run_resolution_plan.py` | NEW `_build_steps_from_structure()` | Create helper function | ~110 |
| `run_resolution_plan.py` | `generate_plan()` | Check for structured steps first | ~380-420 |

---

## API Call Impact

No new API calls added. This fix preserves existing LLM enhancement without additional cost.

- Knowledge Search: 5 OpenRouter calls per ticket (unchanged)
- Diagnostics: No API (unchanged)
- Resolution Plan: No API (unchanged)

---

## Backwards Compatibility

The fix maintains backwards compatibility:
- If `resolution_steps` field is missing (old data), falls back to text parsing
- If structured steps parsing fails, falls back to text parsing
- All existing code paths remain functional