---
description: Review code for correctness, conventions, and edge cases
---

Review the code at $ARGUMENTS based on these repo conventions:

1. **Correctness**: Does it do what was asked?
2. **Conventions**: 
   - snake_case naming
   - `print()` with dividers (`━`)
   - UTF-8 reconfigure on Windows (sys.stdout.reconfigure)
   - Functional style (no new classes unless file already uses them)
3. **Edge cases**: None handling, empty inputs, missing keys
4. **Repo rules**:
   - No hardcoded incident numbers (use discovery via data/extractions/)
   - Priority-folder layout (priority_1_critical, etc.)
   - ServiceNow safety: work notes only, never customer-visible
   - Never auto-resolve P1/P2/Security incidents

Output format:
- ✅ CORRECT: brief explanation
- 🔧 IMPROVE: specific suggestion
- ❌ ISSUE: what needs fixing

After reviewing, run the tests if they exist and report results.