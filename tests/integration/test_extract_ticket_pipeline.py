"""
Lesson 2.3 — Stage-1 integration test

Target: tests/integration/test_extract_ticket_pipeline.py
Combines: responses (Lesson 2.2) + tmp_path (Lesson 1.8)

Level: 2 — Guided Build

How to run:
    python -m pytest tests/integration/test_extract_ticket_pipeline.py -v

From AUTOMATION_COURSE.md L455-458:
- Combine responses with tmp_path
- Call main() 
- Assert file exists, JSON parses, priority folder matches
"""

import pytest
import responses
import json
import importlib.util
import os
import sys
from pathlib import Path


# Load the extract_ticket module
def _load_module():
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = project_root / "scripts" / "extract_ticket.py"
    spec = importlib.util.spec_from_file_location("extract_ticket", str(script_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_extract = _load_module()
main = _extract.main


# ---------------------------------------------------------------------------
# Integration tests using parametrized approach
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw_value,expected_folder", [
    ("1 - Critical", "priority_1_critical"),
    ("2", "priority_2_high"),
    ("3", "priority_3_moderate"),
])
@responses.activate
def test_extract_ticket_pipeline_writes_to_correct_priority_folder(tmp_path, monkeypatch, raw_value, expected_folder):
    """Test that incidents with different priorities go to correct folders."""
    INSTANCE_URL = _extract.INSTANCE_URL
    
    # Mock list API
    responses.add(
        responses.GET, 
        f"{INSTANCE_URL}/api/now/table/incident",
        json={
            "result": [
                {"number": {"display_value": "INC0000001"}, "priority": {"display_value": raw_value}}
            ]
        }, 
        status=200
    )
    
    # Mock detail API
    responses.add(
        responses.GET,
        f"{INSTANCE_URL}/api/now/table/incident/INC0000001",
        json={
            "result": [{
                "number": {"display_value": "INC0000001"},
                "short_description": {"display_value": "Test incident"},
                "priority": {"display_value": raw_value},
                "state": {"display_value": "New"},
                "category": {"display_value": "software"}
            }]
        },
        status=200
    )
    
    test_args = ["extract_ticket.py", "--recent-day", "--sample-limit", "1"]
    monkeypatch.setattr(sys, "argv", test_args)
    
    original_cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        try:
            main()
        except SystemExit as e:
            if e.code != 0:
                raise
        
        priority_folder = tmp_path / "data" / "extractions" / expected_folder
        files = list(priority_folder.glob("INC0000001_raw.json"))
        assert len(files) == 1, f"Expected 1 file in {expected_folder}, found {len(files)}"
        
        with open(files[0]) as f:
            data = json.load(f)
            assert data is not None
    finally:
        os.chdir(original_cwd)