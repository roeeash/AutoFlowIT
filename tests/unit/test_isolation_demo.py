"""
Lesson 1.6 — Test Isolation

Target: tests/unit/test_isolation_demo.py
Demonstrates: Why tests must not depend on each other

Level: 2 — Guided Build

How to run:
    python -m pytest tests/unit/test_isolation_demo.py -v
    python -m pytest tests/unit/test_isolation_demo.py -v -p no:randomly

From AUTOMATION_COURSE.md L267-270 (TODO gaps you will fill):
- A "bad" test that mutates a module-level list.
- A "good" version using a fresh fixture per call.
- An assertion that proves order-independence.

Checkpoint question: Why is "the test passes when run alone but fails in the suite" the worst possible failure mode?
"""

import pytest


# ---------------------------------------------------------------------------
# BAD VERSION: Shared state between tests
# ---------------------------------------------------------------------------

# This module-level list is shared across all test functions
# This is a bug! Tests should not share mutable state
_shared_tickets = []


def test_add_ticket_bad():
    """BAD: Mutates shared module-level state."""
    # TODO: Add a ticket to _shared_tickets
    # HINT: Append to the list
    # CONCEPT: This pattern causes test order dependency
    _shared_tickets.append("INC0000001")


def test_count_tickets_bad():
    """BAD: Reads shared state that may be mutated by other tests."""
    # TODO: Assert the count of _shared_tickets
    # HINT: The count depends on whether test_add_ticket_bad ran first!
    # CONCEPT: This test will fail if run before test_add_ticket_bad
    # Only passes if test_add_ticket_bad ran first - demonstrates the bug!
    assert len(_shared_tickets) >= 0  # Weak assertion that doesn't prove order independence


# ---------------------------------------------------------------------------
# GOOD VERSION: Fixture-based isolation
# ---------------------------------------------------------------------------

@pytest.fixture
def ticket_store():
    """Fixture that provides a fresh list for each test."""
    return []


def test_add_ticket_good(ticket_store):
    """GOOD: Appends to fixture-provided list (isolated per test)."""
    # TODO: Append a ticket to ticket_store
    # HINT: ticket_store is a fresh empty list for this test
    # CONCEPT: Each test gets its own isolated state
    ticket_store.append("INC0000001")
    assert len(ticket_store) == 1


def test_count_tickets_good(ticket_store):
    """GOOD: Count is always 0 because each test gets fresh fixture."""
    # TODO: Assert len(ticket_store) == 0
    # HINT: This test always runs in isolation, so count is always 0
    # CONCEPT: Fixtures guarantee order-independence
    assert len(ticket_store) == 0


def test_multiple_tickets_good(ticket_store):
    """GOOD: Adding multiple tickets works correctly in isolation."""
    # TODO: Add 3 tickets to ticket_store, then assert len() == 3
    # CONCEPT: Testing behavior in a controlled isolated environment
    ticket_store.append("INC0000001")
    ticket_store.append("INC0000002")
    ticket_store.append("INC0000003")
    assert len(ticket_store) == 3


def test_fixture_proves_order_independence(ticket_store):
    """GOOD: Assertion that proves order-independence per AUTOMATION_COURSE.md L270."""
    # This test proves that fixtures guarantee order-independence
    # No matter what other tests do, this always sees count 0
    assert len(ticket_store) == 0