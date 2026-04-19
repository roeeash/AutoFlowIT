"""
Lesson 1.1 — Anatomy of a Test (Arrange / Act / Assert)

Target: tests/unit/test_display_val.py
Testing: scripts/extract_ticket.py::_display_val

Level: 1 — Copy & Understand (1-2 small gaps)

How to run:
    python -m pytest tests/unit/test_display_val.py -v

Checkpoint question: Why is "Arrange / Act / Assert" useful even when the test could fit on one line?
"""

import importlib.util
from pathlib import Path


# Load the extract_ticket module directly (works regardless of working directory)
def _load_display_val():
    # Get project root (parent of tests directory)
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = project_root / "scripts" / "extract_ticket.py"
    spec = importlib.util.spec_from_file_location("extract_ticket", str(script_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module._display_val


_display_val = _load_display_val()


# ---------------------------------------------------------------------------
# Arrange / Act / Assert — Test the _display_val function
# ---------------------------------------------------------------------------


def test_display_val_none():
    # TODO: Call _display_val with None and assert it returns an empty string
    # HINT: Look at the function definition in extract_ticket.py lines 238-242
    # CONCEPT: The Arrange/Act/Assert pattern — set up input, run function, check output
    # YOUR CODE HERE:
    result = _display_val(None)
    assert result == ""


def test_display_val_empty_string():
    # TODO: Call _display_val with "" and assert it returns ""
    # HINT: The function should return the empty string as-is
    # CONCEPT: Edge case handling — empty string is a valid input
    # YOUR CODE HERE:
    result = _display_val("")
    assert result == ""


def test_display_val_regular_string():
    # TODO: Call _display_val with "hello" and assert it returns "hello"
    # HINT: A regular string should pass through unchanged
    # CONCEPT: Happy path — the most common case
    # YOUR CODE HERE:
    result = _display_val("hello")
    assert result == "hello"


def test_display_val_dict_with_display_value():
    # TODO: Call _display_val with {"display_value": "Server-01"} and assert it returns "Server-01"
    # HINT: This is ServiceNow's common format — dict with a "display_value" key
    # CONCEPT: Real-world data shape — handling API responses
    # YOUR CODE HERE:
    result = _display_val({"display_value": "Server-01"})
    assert result == "Server-01"

def test_display_val_dict_without_display_value():
    # TODO: Call _display_val with {"name": "test"} (no "display_value") and assert it returns the str of the dict
    # HINT: The function falls back to str(val) when "display_value" is missing
    # CONCEPT: Fallback behavior — what happens when expected keys are missing
    # YOUR CODE HERE:
    result = _display_val({"name": "test"})
    assert result == "{'name': 'test'}"