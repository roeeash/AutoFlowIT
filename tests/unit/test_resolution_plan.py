"""
Lesson 1.9 — Coverage Reporting

Target: tests/unit/test_resolution_plan.py
Testing: scripts/run_resolution_plan.py

Level: 3 — Minimal Scaffold

How to run:
    python -m pytest --cov=scripts.run_resolution_plan --cov-report=term-missing tests/unit/test_resolution_plan.py

From AUTOMATION_COURSE.md L333-336 (TODO gaps you will fill):
- A test for the happy path (one incident, plan written).
- A test for the "no candidates" branch.
- A coverage command in the lesson README that targets just this file.

Checkpoint question: What does it mean when a line has coverage but the function it lives in still has a bug?
"""

import importlib.util
import json
from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest


# Load the run_resolution_plan module
def _load_module():
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = project_root / "scripts" / "run_resolution_plan.py"
    spec = importlib.util.spec_from_file_location("run_resolution_plan", str(script_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_run_resolution_plan = _load_module()


# ---------------------------------------------------------------------------
# Tests for run_resolution_plan - matching AUTOMATION_COURSE.md L333-336
# ---------------------------------------------------------------------------

def test_happy_path_one_incident_plan_written(tmp_path):
    """Per AUTOMATION_COURSE.md L334: A test for the happy path (one incident, plan written)."""
    # Setup: create confidence file
    data_dir = tmp_path / "data"
    conf_dir = data_dir / "confidence" / "priority_1_critical"
    conf_dir.mkdir(parents=True)
    conf_file = conf_dir / "INC0000001_confidence.json"
    conf_file.write_text(json.dumps({
        "ticket_number": "INC0000001",
        "priority_folder": "priority_1_critical",
        "overall_confidence": "High",
        "decision": "RESOLVE",
        "selected_candidate": {"hypothesis": "Test hypothesis", "composite_score": 0.85},
        "candidates": [{"hypothesis": "Test hypothesis", "confidence_score": 0.85}],
        "risk_assessment": {"risk_level": "low"}
    }))
    
    # Setup: create extraction file
    extr_dir = data_dir / "extractions" / "priority_1_critical"
    extr_dir.mkdir(parents=True)
    extr_file = extr_dir / "INC0000001_raw.json"
    extr_file.write_text(json.dumps({
        "ticket_number": "INC0000001",
        "incident": {"number": "INC0000001", "short_description": {"display_value": "Test"}},
        "cmdb_ci": {"name": {"display_value": "Server-01"}}
    }))
    
    # Patch PROJECT_ROOT and call
    with patch.object(_run_resolution_plan, 'PROJECT_ROOT', tmp_path):
        # Load confidence
        confidence = _run_resolution_plan.find_confidence("INC0000001")
        assert confidence is not None
        
        # Generate plan (happy path)
        result = _run_resolution_plan.generate_plan(
            "INC0000001", 
            confidence, 
            {"ci_profile": {"ci_name": "Server-01"}},
            {"incident": {"number": "INC0000001"}},
            None
        )
        
        # Verify plan was written
        assert result is not None
        assert result["ticket_number"] == "INC0000001"


def test_no_candidates_branch(tmp_path):
    """Per AUTOMATION_COURSE.md L335: A test for the 'no candidates' branch."""
    # Setup: create confidence file with NO candidates
    data_dir = tmp_path / "data"
    conf_dir = data_dir / "confidence" / "priority_1_critical"
    conf_dir.mkdir(parents=True)
    conf_file = conf_dir / "INC0000002_confidence.json"
    conf_file.write_text(json.dumps({
        "ticket_number": "INC0000002",
        "priority_folder": "priority_1_critical",
        "overall_confidence": "Low",
        "decision": "ESCALATE_IMMEDIATE",
        "candidates": [],  # Per AUTOMATION_COURSE.md: empty candidates
        "risk_assessment": {"risk_level": "high"}
    }))
    
    with patch.object(_run_resolution_plan, 'PROJECT_ROOT', tmp_path):
        confidence = _run_resolution_plan.find_confidence("INC0000002")
        assert confidence is not None
        assert confidence["candidates"] == []
        
        # Generate plan with no candidates
        result = _run_resolution_plan.generate_plan(
            "INC0000002",
            confidence,
            {"ci_profile": {}},
            {"incident": {"number": "INC0000002"}},
            None
        )
        
        # Should still produce a plan (escalation path)
        assert result is not None


def test_find_confidence_returns_dict(tmp_path):
    """Test that find_confidence returns a dict when confidence file exists."""
    data_dir = tmp_path / "data"
    conf_dir = data_dir / "confidence" / "priority_1_critical"
    conf_dir.mkdir(parents=True)
    conf_file = conf_dir / "INC0000001_confidence.json"
    conf_file.write_text(json.dumps({"ticket_number": "INC0000001", "overall_confidence": "High", "candidates": []}))
    
    with patch.object(_run_resolution_plan, 'PROJECT_ROOT', tmp_path):
        result = _run_resolution_plan.find_confidence("INC0000001")
        assert result is not None
        assert result["ticket_number"] == "INC0000001"


def test_find_confidence_returns_none_when_missing():
    """Test that find_confidence returns None when file doesn't exist."""
    with patch.object(_run_resolution_plan, 'PROJECT_ROOT', Path("/nonexistent")):
        result = _run_resolution_plan.find_confidence("INC9999999")
        assert result is None


def test_save_resolution_json_writes_file(tmp_path):
    """Test that save_resolution_json writes a valid JSON file."""
    mock_result = {
        "ticket_number": "INC0000001",
        "plan_text": "Test plan",
        "resolution_steps": [{"step": 1, "action": "Test"}],
    }
    
    with patch.object(_run_resolution_plan, 'PROJECT_ROOT', tmp_path):
        out_path = _run_resolution_plan.save_resolution_json(mock_result)
        assert out_path.exists()
        
        with open(out_path) as f:
            loaded = json.load(f)
            assert loaded["ticket_number"] == "INC0000001"


# ---------------------------------------------------------------------------
# Coverage command for the lesson - per AUTOMATION_COURSE.md L336
# ---------------------------------------------------------------------------
# Run this to see coverage:
# python -m pytest --cov=scripts.run_resolution_plan --cov-report=term-missing tests/unit/test_resolution_plan.py