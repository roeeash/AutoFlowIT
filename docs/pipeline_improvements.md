# Pipeline Improvements Documentation

## Date: 2026-04-11

## Summary

This document describes the improvements made to the IT Resolution Agent pipeline to enhance the quality of resolution plans generated from knowledge base articles.

---

## Changes Made

### 1. Knowledge Search Enhancement (`scripts/openrouter_api_call.py`)

**Purpose:** Transform raw KB article content into actionable resolution steps using OpenRouter LLM.

**Changes:**
- Created `call_openrouter()` function to make API calls
- Created `enhance_solution()` function that transforms KB content into structured steps
- Added prompt that instructs LLM to:
  - Identify if KB describes past incident, workaround, or configuration
  - Extract actionable steps with expected results
  - Classify resolution type (workaround, configuration_fix, root_cause_identified, no_solution_available)

**New JSON fields added to candidate_solutions:**
```json
{
  "solution_summary": "The reported outage was due to power failure...",
  "resolution_steps": [
    {"step": 1, "action": "Verify current service status", "expected": "Confirm availability"}
  ],
  "resolution_type": "configuration_fix",
  "llm_confidence": "high",
  "raw_kb_content": "Original KB text preserved"
}
```

---

### 2. Knowledge Search Integration (`scripts/run_knowledge_search.py`)

**Purpose:** Call LLM for each candidate solution during KB search.

**Changes:**
- Added import for `enhance_solution` from openrouter_api_call
- Modified `build_candidates()` to call LLM for each ranked document
- Added new fields to output JSON

**API Usage:** 5 calls per ticket (one per candidate, max 5)

---

### 3. Diagnostics Enhancement (`scripts/run_diagnostics.py`)

**Purpose:** Use LLM-enhanced resolution steps in diagnostic output.

**Changes:**
- Updated `_extract_resolution_path()` to check for new `resolution_steps` field
- Now extracts structured steps from LLM output instead of raw KB text

---

### 4. Resolution Plan Parsing (`scripts/run_resolution_plan.py`)

**Purpose:** Parse LLM-style step-by-step plans correctly.

**Changes:**
- Updated `_parse_resolution_steps()` to detect "Step N:" pattern
- Falls back to sentence splitting if no pattern found
- Added `_make_actionable()` function to transform raw text into imperative actions

---

### 5. Resolution Writer Skill (`prompts/RESOLUTION_WRITER_SKILL.md`)

**Purpose:** Quality guidelines for resolution plans.

**Changes:**
- Added "Action vs. Title" guidance
- Updated template to include explicit Title/Action separation
- Updated quality checklist

---

## Re-run Results

### Selective Re-run (Minimizing API Calls)

**Audit found:**
- 73 total extraction files
- 23 knowledge search files
- Only 4 had LLM enhancement initially
- 19 needed re-processing

**Selective approach:** Only re-processed tickets with bad resolution plans
- Identified 3 tickets needing re-run: INC0000002, INC0000005, INC0000013
- API calls used: 3 tickets × 5 candidates = **15 calls**

**Results after re-run:**

| Ticket | Before | After |
|--------|--------|-------|
| INC0000005 | Raw KB text "Sales Force Automation is DOWN..." | 3 actionable steps |
| INC0000013 | Raw KB text "Email Interruption..." | 5 actionable steps |
| INC0000002 | Still has issues (wrong KB selected) | 1 step - KB mismatch |

**Final Quality:**
- 7 resolution plans have good actionable steps
- 1 plan still has issues (INC0000002 - KB selection problem)

---

## Remaining Issue: INC0000002

**Root Cause:** The KB search returns multiple candidates, but the diagnostic stage picks the first one (highest score). For INC0000002:
- Candidate A: KB0000009 (Copyrighted Files) - score 0.4 - irrelevant to file share access
- Candidate E: KB0000015 (User Management) - score 0.4 - has proper steps but not selected

This is a **candidate selection** problem, not a resolution generation problem. The pipeline needs to better rank candidates based on actual incident relevance, not just embedding similarity scores.

**Potential Fix:** Modify diagnostic stage to check if top candidate's resolution_type is "no_solution_available" and skip to next candidate.

---

## API Call Summary

| Phase | Action | Calls |
|-------|--------|-------|
| Initial LLM integration | 4 tickets | 20 |
| Selective re-run | 3 tickets | 15 |
| **Total** | | **35** |

vs. re-running all 19 old format files = ~95 calls

**Savings: 63% reduction**

---

## Future Improvements

1. **Caching:** Add KB enhancement caching to avoid re-processing same articles (see `docs/future_kb_caching.md`)
2. **Candidate Selection:** Improve diagnostic to skip irrelevant KB articles
3. **Confidence Scoring:** Use `resolution_type` and `llm_confidence` fields to adjust composite scores