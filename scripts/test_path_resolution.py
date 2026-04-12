"""
Tests for path resolution in the pipeline scripts.

Verifies that discovery functions resolve paths relative to PROJECT_ROOT
regardless of the current working directory.

Usage:
    python scripts/test_path_resolution.py
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

# Set up imports from scripts/
_SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_SCRIPTS_DIR))


class TestDiscoverAllExtractions(unittest.TestCase):
    """Test discover_all_extractions() finds files via PROJECT_ROOT."""

    def test_finds_extractions_from_project_root(self):
        from run_knowledge_search import discover_all_extractions

        items = discover_all_extractions()
        self.assertGreater(len(items), 0, "Should find extraction files")
        for ticket, folder in items:
            self.assertTrue(ticket.startswith("INC"), f"Ticket should start with INC: {ticket}")
            self.assertTrue(folder.startswith("priority_"), f"Folder should be a priority folder: {folder}")

    def test_finds_extractions_from_different_cwd(self):
        """Discovery must work even when cwd is not the project root."""
        from run_knowledge_search import discover_all_extractions

        original_cwd = os.getcwd()
        try:
            os.chdir(tempfile.gettempdir())
            items = discover_all_extractions()
            self.assertGreater(len(items), 0,
                               "Should find extractions even when cwd is temp dir")
        finally:
            os.chdir(original_cwd)

    def test_diagnostics_discover_matches_knowledge_discover(self):
        """Both scripts should discover the same set of extractions."""
        from run_knowledge_search import discover_all_extractions as ks_discover
        from run_diagnostics import discover_all_extractions as diag_discover

        ks_items = ks_discover()
        diag_items = diag_discover()
        self.assertEqual(
            set(ks_items), set(diag_items),
            "Both discovery functions should return the same tickets"
        )


class TestFindExtraction(unittest.TestCase):
    """Test find_extraction() resolves paths via PROJECT_ROOT."""

    def _get_a_ticket_number(self) -> str:
        from run_knowledge_search import discover_all_extractions
        items = discover_all_extractions()
        self.assertGreater(len(items), 0)
        return items[0][0]

    def test_finds_existing_ticket(self):
        from run_diagnostics import find_extraction

        ticket = self._get_a_ticket_number()
        data, folder = find_extraction(ticket)
        self.assertIsNotNone(data, f"Should find extraction for {ticket}")
        self.assertIn("incident", data, "Extraction should have incident key")
        self.assertTrue(folder.startswith("priority_"))

    def test_finds_ticket_from_different_cwd(self):
        from run_diagnostics import find_extraction

        ticket = self._get_a_ticket_number()
        original_cwd = os.getcwd()
        try:
            os.chdir(tempfile.gettempdir())
            data, folder = find_extraction(ticket)
            self.assertIsNotNone(data,
                                 f"Should find {ticket} even when cwd is temp dir")
        finally:
            os.chdir(original_cwd)

    def test_returns_none_for_nonexistent_ticket(self):
        from run_diagnostics import find_extraction

        data, folder = find_extraction("INC9999999")
        self.assertIsNone(data)
        self.assertIsNone(folder)


class TestFindKnowledgeResults(unittest.TestCase):
    """Test find_knowledge_results() resolves paths via PROJECT_ROOT."""

    def test_returns_none_when_no_results_exist(self):
        from run_diagnostics import find_knowledge_results

        result = find_knowledge_results("INC9999999")
        self.assertIsNone(result)

    def test_finds_results_from_different_cwd(self):
        """If any search results exist, they should be findable from any cwd."""
        from run_diagnostics import find_knowledge_results, PROJECT_ROOT

        ks_base = PROJECT_ROOT / "data" / "knowledge_search"
        if not ks_base.exists():
            self.skipTest("No knowledge_search output directory yet")

        # Find an existing result file
        result_files = list(ks_base.rglob("*_search_results.json"))
        if not result_files:
            self.skipTest("No search results generated yet")

        import re
        m = re.match(r"(INC\d+)_search_results\.json", result_files[0].name)
        self.assertIsNotNone(m)
        ticket = m.group(1)

        original_cwd = os.getcwd()
        try:
            os.chdir(tempfile.gettempdir())
            result = find_knowledge_results(ticket)
            self.assertIsNotNone(result,
                                 f"Should find results for {ticket} from temp dir")
        finally:
            os.chdir(original_cwd)


class TestProjectRootConsistency(unittest.TestCase):
    """Verify PROJECT_ROOT is defined consistently across scripts."""

    def test_project_roots_match(self):
        from run_knowledge_search import PROJECT_ROOT as ks_root
        from run_diagnostics import PROJECT_ROOT as diag_root

        self.assertEqual(ks_root, diag_root,
                         "Both scripts should resolve to the same PROJECT_ROOT")

    def test_project_root_contains_data_dir(self):
        from run_knowledge_search import PROJECT_ROOT

        data_dir = PROJECT_ROOT / "data"
        self.assertTrue(data_dir.exists(),
                        f"PROJECT_ROOT/data should exist: {data_dir}")

    def test_project_root_contains_scripts_dir(self):
        from run_knowledge_search import PROJECT_ROOT

        scripts_dir = PROJECT_ROOT / "scripts"
        self.assertTrue(scripts_dir.exists(),
                        f"PROJECT_ROOT/scripts should exist: {scripts_dir}")


class TestBuildSearchQueries(unittest.TestCase):
    """Test that build_search_queries produces queries from extraction data."""

    def test_generates_queries_from_extraction(self):
        from run_knowledge_search import build_search_queries

        extraction = {
            "incident": {
                "short_description": "Application not responding",
                "description": "Users report the app hangs on login page",
                "category": "Software",
                "subcategory": "Operating System",
            },
            "cmdb_ci": {
                "name": "web-server-01",
                "sys_class_name": "Linux Server",
            },
        }
        queries = build_search_queries(extraction)
        self.assertGreaterEqual(len(queries), 3,
                                "Should generate at least 3 queries")

    def test_handles_missing_ci(self):
        from run_knowledge_search import build_search_queries

        extraction = {
            "incident": {
                "short_description": "Email not working",
                "description": "Cannot send or receive emails",
                "category": "Email",
            },
            "cmdb_ci": None,
        }
        queries = build_search_queries(extraction)
        self.assertGreaterEqual(len(queries), 3,
                                "Should generate queries even without CI data")

    def test_handles_empty_extraction(self):
        from run_knowledge_search import build_search_queries

        queries = build_search_queries({})
        # Should not crash; may return fewer queries
        self.assertIsInstance(queries, list)


class TestLanceDBPath(unittest.TestCase):
    """Test that knowledge_common resolves LanceDB path via project root."""

    def test_lancedb_path_is_absolute(self):
        from knowledge_common import knowledge_lancedb_path

        path = knowledge_lancedb_path()
        self.assertTrue(Path(path).is_absolute(),
                        f"LanceDB path should be absolute: {path}")

    def test_lancedb_path_under_project(self):
        from knowledge_common import knowledge_lancedb_path
        from run_knowledge_search import PROJECT_ROOT

        path = Path(knowledge_lancedb_path())
        # Should be under PROJECT_ROOT/data/
        self.assertTrue(
            str(path).startswith(str(PROJECT_ROOT)),
            f"LanceDB path should be under project root: {path}"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
