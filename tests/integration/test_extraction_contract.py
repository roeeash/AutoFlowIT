"""
Lesson 2.5 — Contract test for extraction JSON

Target: tests/integration/test_extraction_contract.py
Pins: The shape of data crossing each pipeline seam

Level: 2 — Guided Build

How to run:
    python -m pytest tests/integration/test_extraction_contract.py -v

From AUTOMATION_COURSE.md L500-503 (TODO gaps you will fill):
- A REQUIRED_TOP_LEVEL_KEYS list.
- A scan of every file under a tmp data/extractions/priority_* folder.
- An assertion that every required key is present.

Checkpoint question: Why is a contract test more durable than asserting the full JSON structure key-by-key?
"""

import json
import pytest
from pathlib import Path


# ---------------------------------------------------------------------------
# Contract test: validates extraction JSON shape
# ---------------------------------------------------------------------------

# Per AUTOMATION_COURSE.md: A REQUIRED_TOP_LEVEL_KEYS list
REQUIRED_TOP_LEVEL_KEYS = [
    "ticket_number",
    "extracted_at",
    "incident",
    "cmdb_ci",
]


def test_extraction_contract_has_required_keys(tmp_path):
    """Per AUTOMATION_COURSE.md: An assertion that every required key is present."""
    # TODO: Create sample extraction JSON and verify all required keys exist
    # YOUR CODE HERE:
    data = {
        "ticket_number": "INC0000001",
        "extracted_at": "2024-01-15T10:00:00Z",
        "incident": {"number": "INC0000001"},
        "cmdb_ci": {"name": "Server-01"}
    }
    
    # 2. Write to tmp_path
    file_path = tmp_path / "INC0000001_raw.json"
    file_path.write_text(json.dumps(data))
    
    # 3. Load it back and verify required keys exist
    with open(file_path) as f:
        loaded = json.load(f)
    
    # 4. Assert each required key is present
    for key in REQUIRED_TOP_LEVEL_KEYS:
        assert key in loaded, f"Missing required key: {key}"

@pytest.mark.parametrize("number,,expected_folder", [
    # YOUR PARAMETRIZE LIST HERE:
    # ("1 - Critical", "priority_1_critical"),
    # ("2", "priority_2_high"),
    # ...
    ("1", "priority_1_critical"),
    ("2", "priority_2_high"),
    ("3", "priority_3_moderate")
])
def test_extraction_contract_all_files_scanned(tmp_path, number, expected_folder):
    """Per AUTOMATION_COURSE.md: A scan of every file under a tmp data/extractions/priority_* folder."""
    # TODO: Create multiple extraction files across priority folders
    # TODO: Scan all files and verify each has required keys
    # YOUR CODE HERE:
    
    data = {
            "ticket_number": f"INC000000{number}",
            "extracted_at": "2024-01-15T10:00:00Z",
            "incident": {"number": f"INC000000{number}"},
            "cmdb_ci": {"name": f"Server-0{number}"}
    }
        
        # 2. Write to tmp_path
    file_path = tmp_path /"data" / "extractions" / f"{expected_folder}" / f"INC000000{number}_raw.json"
    file_path.write_text(json.dumps(data))

     # 3. Load it back and verify required keys exist
    with open(file_path) as f:
        loaded = json.load(f)
    
    # 4. Assert each required key is present
    for key in REQUIRED_TOP_LEVEL_KEYS:
        assert key in loaded, f"Missing required key: {key}"


def test_extraction_contract_incident_fields(tmp_path):
    """Test that incident object has required fields."""
    # TODO: Verify incident dict has number, short_description, priority, state
    # YOUR CODE HERE:
    data = {
        "ticket_number": "INC0000001",
        "extracted_at": "2024-01-15T10:00:00Z",
        "incident": {"number": "INC0000001", "short_description": "", "priority": "critical", "state": "resolved"},
        "cmdb_ci": {"name": "Server-01"}
    }
    # 2. Write to tmp_path
    file_path = tmp_path / "INC0000001_raw.json"
    file_path.write_text(json.dumps(data))
    
    # 3. Load it back and verify required keys exist
    with open(file_path) as f:
        loaded = json.load(f)
    
    # 4. Assert each required key is present
    for key in REQUIRED_TOP_LEVEL_KEYS:
        assert key in loaded, f"Missing required key: {key}"



def test_extraction_contract_ci_fields(tmp_path):
    """Test that cmdb_ci object has required fields."""
    # TODO: Verify cmdb_ci dict has name, sys_class_name, environment
    # YOUR CODE HERE:
    raise NotImplementedError("Complete this test")


def test_extraction_contract_missing_key_fails(tmp_path):
    """Test that missing required key raises AssertionError."""
    # TODO: Create extraction missing a required key, verify it fails
    # YOUR CODE HERE:
    raise NotImplementedError("Complete this test")