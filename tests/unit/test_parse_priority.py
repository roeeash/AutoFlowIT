"""
Lesson 1.5 — Parameterized Tests

Target: tests/unit/test_parse_priority.py
Testing: scripts/extract_ticket.py::priority_folder

Level: 2 — Guided Build

How to run:
    python -m pytest tests/unit/test_parse_priority.py -v

Checkpoint question: Why does parametrize fail loudly per-case instead of bailing out on the first bad input?
"""

import importlib.util
from pathlib import Path
import pytest


# Load the extract_ticket module
def _load_module():
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = project_root / "scripts" / "extract_ticket.py"
    spec = importlib.util.spec_from_file_location("extract_ticket", str(script_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_extract_ticket = _load_module()
priority_folder = _extract_ticket.priority_folder


# ---------------------------------------------------------------------------
# Parameterized tests for priority_folder
# ---------------------------------------------------------------------------

# TODO: Create a parametrize list of (raw_value, expected_folder) covering:
# - "1 - Critical" -> "priority_1_critical"
# - "2" -> "priority_2_high"
# - "  3  " -> "priority_3_moderate" (with extra whitespace)
# - None -> "priority_unknown"
# - "garbage" -> "priority_unknown"
@pytest.mark.parametrize("raw_value,expected_folder", [
    # YOUR PARAMETRIZE LIST HERE:
    # ("1 - Critical", "priority_1_critical"),
    # ("2", "priority_2_high"),
    # ...
    ("1 - Critical", "priority_1_critical"),
    ("2", "priority_2_high"),
    ("  3  ", "priority_3_moderate"),
    (None, "priority_unknown"),
    ("garbage", "priority_unknown"),
])
def test_priority_folder_parametrized(raw_value, expected_folder):
    # TODO: Call priority_folder(raw_value) and assert it returns expected_folder
    # HINT: The function strips whitespace and checks if value starts with "1", "2", etc.
    # CONCEPT: @pytest.mark.parametrize lets one test run with many inputs
    # YOUR CODE HERE:
    result = priority_folder(raw_value)
    assert result == expected_folder



def test_priority_folder_single_digit():
    """Test single digit priority mapping."""
    # TODO: Test that "4" maps to "priority_4_low"
    # CONCEPT: Happy path with single digit
    # YOUR CODE HERE:
    result = priority_folder("4")
    assert result == "priority_4_low"
    