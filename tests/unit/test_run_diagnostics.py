"""
Lesson 1.3 — Test Naming and File Layout

Target: tests/unit/test_run_diagnostics.py
Testing: smoke test that imports scripts.run_diagnostics

Level: 1 — Copy & Understand

How to run:
    python -m pytest tests/unit -v

Checkpoint question: Why is "imports without error" a meaningful first test even though it asserts almost nothing?
"""

import importlib.util
from pathlib import Path


# Load the run_diagnostics module directly (works regardless of working directory)
def _load_module():
    project_root = Path(__file__).resolve().parent.parent.parent
    script_path = project_root / "scripts" / "run_diagnostics.py"
    spec = importlib.util.spec_from_file_location("run_diagnostics", str(script_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

_run_diagnostics = _load_module()

# Module-level import test - verify it loads without error
def test_module_imports_without_error():
    assert _run_diagnostics is not None


def test_smoke():
    assert hasattr(_run_diagnostics, "main")