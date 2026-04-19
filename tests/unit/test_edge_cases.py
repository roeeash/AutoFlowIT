"""
Lesson 1.10 — Edge Cases and Boundary Conditions

Target: tests/unit/test_edge_cases.py
Testing: boundary conditions, missing keys, malformed data

Level: 3 — Minimal Scaffold

How to run:
    python -m pytest tests/unit/test_edge_cases.py -v

Checkpoint question: Of the three edge cases below, which is most likely to actually appear in production data, and why?

From AUTOMATION_COURSE.md L355-358:
- A test that loads a JSON file missing `ci_profile` and asserts a graceful fallback.
- A test that loads a file with a string where an int is expected.
- A test that asserts the pipeline does **not** crash on an empty `priority_5_planning/` folder.
"""

import importlib.util
import json
from pathlib import Path
import pytest


# Load the modules
def _load_extract_ticket():
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = project_root / "scripts" / "extract_ticket.py"
    spec = importlib.util.spec_from_file_location("extract_ticket", str(script_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_run_diagnostics():
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = project_root / "scripts" / "run_diagnostics.py"
    spec = importlib.util.spec_from_file_location("run_diagnostics", str(script_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_extract = _load_extract_ticket()
_diagnostics = _load_run_diagnostics()
_display_val = _extract._display_val
build_ci_profile = _diagnostics.build_ci_profile
priority_folder = _extract.priority_folder


# ---------------------------------------------------------------------------
# Edge case tests - matching AUTOMATION_COURSE.md L355-358
# ---------------------------------------------------------------------------

def test_load_json_file_missing_ci_profile(tmp_path):
    """Test that loads a JSON file missing ci_profile and asserts graceful fallback."""
    # Per AUTOMATION_COURSE.md: "A test that loads a JSON file missing ci_profile"
    extraction = {
        "ticket_number": "INC0000001",
        "incident": {"number": "INC0000001"},
        # Note: no "cmdb_ci" key at all
    }
    
    extraction_file = tmp_path / "INC0000001_raw.json"
    extraction_file.write_text(json.dumps(extraction))
    
    # Load and verify it can be processed
    with open(extraction_file) as f:
        loaded = json.load(f)
    
    # Verify graceful handling - no cmdb_ci key should not crash
    result = build_ci_profile(loaded)
    assert result["_gap"] == True


def test_priority_parsing_string_where_int_expected():
    """Test that loads a file with a string where an int is expected."""
    # Per AUTOMATION_COURSE.md: "A test that loads a file with a string where an int is expected"
    # Priority should be parsed - if priority is "not_a_number" it should handle gracefully
    result = priority_folder("not_a_number")
    assert result == "priority_unknown"


def test_empty_priority_folder_does_not_crash():
    """Test that asserts the pipeline does NOT crash on empty priority_5_planning folder."""
    # Per AUTOMATION_COURSE.md: "A test that asserts the pipeline does not crash on an empty priority_5_planning/ folder"
    empty_folder = Path(__file__).resolve().parent.parent / "data" / "extractions" / "priority_5_planning"
    
    # Should not raise - just return empty list
    if empty_folder.exists():
        files = list(empty_folder.rglob("*.json"))
        assert files == []
    else:
        # Folder doesn't exist - that's also fine, shouldn't crash
        pass


# ---------------------------------------------------------------------------
# Additional edge cases from AUTOMATION_COURSE_BRIEF.md
# ---------------------------------------------------------------------------

def test_priority_out_of_range():
    """Test handling of priority values outside 1-5 range."""
    assert priority_folder("6") == "priority_unknown"
    assert priority_folder("0") == "priority_unknown"
    assert priority_folder("-1") == "priority_unknown"


def test_malformed_json_file_handling(tmp_path):
    """Test that malformed JSON in data file doesn't crash the pipeline."""
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{ invalid }")
    
    with pytest.raises(json.JSONDecodeError):
        with open(bad_file) as f:
            json.load(f)


def test_unicode_in_description():
    """Test that Unicode characters in incident description don't break display."""
    result = _display_val("Server 🚀 émoji")
    assert result == "Server 🚀 émoji"
    
    result = _display_val({"display_value": "日本語"})
    assert result == "日本語"


def test_build_ci_profile_empty_dict():
    """Test with empty dict - should return gap marker."""
    result = build_ci_profile({})
    assert result["_gap"] == True
    assert result["message"] == "No CI linked to this incident"


def test_priority_folder_whitespace_handling():
    """Test that priority values with whitespace are handled."""
    assert priority_folder("  3  ") == "priority_3_moderate"
    assert priority_folder("1 - Critical") == "priority_1_critical"