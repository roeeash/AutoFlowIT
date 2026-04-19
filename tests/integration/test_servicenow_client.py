"""
Lesson 2.2 — HTTP mocking with `responses`

Target: tests/integration/test_servicenow_client.py
Uses: responses==0.25.* library

Level: 2 — Guided Build

How to run:
    python -m pytest tests/integration/test_servicenow_client.py -v

From AUTOMATION_COURSE.md L433-436 (TODO gaps you will fill):
- A @responses.activate decorator on the test.
- A responses.add(GET, "https://your-instance/api/now/table/incident/...", json={...}, status=200) call.
- An assertion that the parsed Incident object has the right number and priority.

Checkpoint question: Why is asserting on the requested URL inside the mock more valuable than asserting only on the parsed result?
"""

import responses
import importlib.util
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
table_api_get = _extract.table_api_get


# ---------------------------------------------------------------------------
# Tests using responses library - per AUTOMATION_COURSE.md L433-436
# ---------------------------------------------------------------------------

@responses.activate
def test_servicenow_client_returns_parsed_incident():
    """Per AUTOMATION_COURSE.md: A @responses.activate decorator + responses.add with json and status=200."""
    # TODO: responses.add(responses.GET, "https://your-instance/api/now/table/incident/...", json={...}, status=200)
    # YOUR CODE HERE:
    mock_url = "https://your-instance/api/now/table/incident/"
    mock_response_body = {
        "result": [
            {"number": "INC0010001", "priority": "1 - Critical"},
            {"number": "INC0010002", "priority": "2 - High"}
        ]
    }
    responses.add(
        method=responses.GET,
        url=mock_url,
        json=mock_response_body,
        status=200,
        match_querystring=False 
    )
    results = table_api_get(table="incident", query="active=true", fields="number,priority")
    assert results is not None
    assert len(results) == 2
    assert results[0]["number"] == "INC0010001"
    assert results[0]["priority"] == "1 - Critical"


@responses.activate
def test_servicenow_client_url_assertion():
    """Per AUTOMATION_COURSE.md: Asserting the URL + method."""
    
    # 1. Setup the mock
    # We use a regex or a simple string. 
    # Since we want to check params, we can just mock the base URL.
    mock_url = "https://your-instance/api/now/table/incident"
    responses.add(responses.GET, mock_url, json={"result": []}, status=200, match_querystring=False)

    # 2. Execute the function
    # This triggers the 'requests.get' call internally
    table_api_get(
        table="incident", 
        query="priority=1", 
        fields="number,short_description"
    )

    # 3. Assertions on the 'call' object
    assert len(responses.calls) == 1
    request_made = responses.calls[0].request
    
    # Check the base URL and method
    assert request_made.method == "GET"
    assert mock_url in request_made.url
    
    # Check that the query parameters were correctly injected into the string
    assert "sysparm_query=priority%3D1" in request_made.url
    assert "sysparm_fields=number%2Cshort_description" in request_made.url


@responses.activate
def test_servicenow_client_handles_error_response():
    """Per AUTOMATION_COURSE.md: Mock a 500 Internal Server Error response."""
    # TODO: responses.add with status=500
    # YOUR CODE HERE:
    mock_url = "https://your-instance/api/now/table/incident"
    responses.add(responses.GET, mock_url, json={"result": []}, status=500)
    result = table_api_get(
        table="incident", 
        query="priority=1", 
        fields="number,short_description"
    ) 
    assert result is None