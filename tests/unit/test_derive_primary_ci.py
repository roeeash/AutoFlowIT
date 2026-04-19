"""
Lesson 1.4 — Assertions

Target: tests/unit/test_derive_primary_ci.py
Testing: scripts/run_diagnostics.py::build_ci_profile

Level: 2 — Guided Build (~50% logic missing)

How to run:
    python -m pytest tests/unit/test_derive_primary_ci.py -v

Checkpoint question: When should you assert on an exception type instead of its message string?
"""

import importlib.util
from pathlib import Path


# Load the run_diagnostics module directly
def _load_module():
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = project_root / "scripts" / "run_diagnostics.py"
    spec = importlib.util.spec_from_file_location("run_diagnostics", str(script_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_run_diagnostics = _load_module()
build_ci_profile = _run_diagnostics.build_ci_profile


# ---------------------------------------------------------------------------
# Test build_ci_profile function
# ---------------------------------------------------------------------------


def test_build_ci_profile_with_valid_ci():
    """Test that a valid CI dict produces expected output."""
    # TODO: Create a sample extraction with a valid cmdb_ci dict
    # HINT: Extraction format has "cmdb_ci" key with dict containing "name", "sys_class_name", etc.
    # CONCEPT: Equality assertion — full dict in, expected fields out
    # YOUR CODE HERE:
    cmdb_ci = {
        "name": {"display_value": "Server-01"},
        "sys_class_name": {"display_value": "Server"},
        "environment": {"display_value": "Production"},
        "operational_status": {"display_value": "Online"},
        "owned_by": {"display_value": "Infra Team"},
        "location": {"display_value": "DC-1"},
    }
    extraction = {
        "cmdb_ci": cmdb_ci,
    }
    result = build_ci_profile(extraction)
    assert result["ci_name"] == "Server-01"
    assert result["ci_class"] == "Server"
    assert result["ci_environment"] == "Production"
    assert result["ci_status"] == "Online"
    assert result["ci_owner"] == "Infra Team"
    assert result["ci_location"] == "DC-1"


def test_build_ci_profile_no_ci():
    """Test that missing CI produces a gap marker."""
    # TODO: Test that extraction without cmdb_ci returns {"_gap": True, "message": ...}
    # HINT: Use pytest.raises() to check for the gap marker dict
    # CONCEPT: pytest.raises for expected exceptions (or in this case, expected return value)
    # YOUR CODE HERE:
    extraction = {}
    result = build_ci_profile(extraction)
    assert result["_gap"] == True
    assert result["message"] == "No CI linked to this incident"


def test_build_ci_profile_fallback_display():
    """Test that missing optional fields get fallback values."""
    # TODO: Test that missing "environment" returns "[not provided]"
    # HINT: Use assert to check for the fallback string
    # CONCEPT: Truthiness assertion on fallback branch
    # YOUR CODE HERE:
    cmdb_ci = {
        "name": {"display_value": "Server-01"},
        "sys_class_name": {"display_value": "Server"},
        "environment": None,
        "operational_status": {"display_value": "Online"},
        "owned_by": {"display_value": "Infra Team"},
        "location": {"display_value": "DC-1"},
    }
    extraction = {
        "cmdb_ci": cmdb_ci,
    }
    result = build_ci_profile(extraction)
    assert result["ci_environment"] == "[not provided]"
    assert result["ci_status"] == "Online"
    assert result["ci_owner"] == "Infra Team"
    assert result["ci_location"] == "DC-1"


def test_build_ci_profile_empty_ci():
    """Test that an empty CI dict produces a gap marker."""
    # TODO: Test that extraction with empty cmdb_ci dict ({}) returns gap marker
    # HINT: An empty dict is falsy, so it should trigger the gap path
    # CONCEPT: Edge case — empty input
    # YOUR CODE HERE:
    result = build_ci_profile({})
    assert result["_gap"] == True
    assert result["message"] == "No CI linked to this incident"
    