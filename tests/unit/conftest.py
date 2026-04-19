"""
Lesson 1.8 — Fixtures: Temp Dirs

Shared fixtures for unit tests (conftest.py should only contain fixtures, not tests)

Checkpoint question: Why tmp_path instead of tempfile.mkdtemp() directly?
"""

import pytest
from pathlib import Path


# ---------------------------------------------------------------------------
# Shared fixtures for unit tests
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_extraction():
    """Provides a sample extraction dict for testing."""
    return {
        "ticket_number": "INC0000001",
        "incident": {
            "number": {"display_value": "INC0000001"},
            "short_description": {"display_value": "Test incident"},
            "priority": {"display_value": "1 - Critical"},
            "state": {"display_value": "New"},
            "category": {"display_value": "software"},
        },
        "cmdb_ci": {
            "name": {"display_value": "TEST-SERVER-01"},
            "sys_class_name": {"display_value": "Server"},
            "environment": {"display_value": "Production"},
            "operational_status": {"display_value": "Online"},
            "owned_by": {"display_value": " infra-team"},
            "location": {"display_value": "DC-1"},
            "_sys_id": "sys_id_12345",
            "_relationships": [],
        },
        "recent_changes": [],
        "similar_incidents": [],
    }


@pytest.fixture
def sample_kb_result():
    """Provides a sample KB search result for testing."""
    return {
        "query": "server not responding",
        "documents_retrieved_total": 5,
        "documents_above_threshold": 3,
        "top_documents_for_context": [
            {
                "source": "KB0000123 — Server Health Check Guide",
                "section": "Troubleshooting",
                "excerpt": "Check server connectivity and restart services if needed.",
                "score": 0.85,
            }
        ],
        "candidate_solutions": [
            {
                "primary_source": "KB0000123 — Server Health Check Guide",
                "score": 0.85,
                "resolution_steps": [
                    {"step": 1, "action": "Check network connectivity"},
                    {"step": 2, "action": "Verify service status"},
                ],
                "solution_summary": "Restart the service and verify connectivity.",
            }
        ],
    }