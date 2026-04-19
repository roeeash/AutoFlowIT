# AutoflowIT Automation Course

> A repo-aware, hands-on automation curriculum tailored to **this** codebase.
> Generated under the `automation-teacher` skill contract.

---

## How to Use This Course

This is a **course plan**, not a set of pre-written solutions. Each lesson points at a real file in the AutoflowIT repo and describes the boilerplate you will generate together with Claude when you start the lesson.

To begin a lesson, say in chat:

> `start Module 1, Lesson 1`

Claude will then:

1. Re-inspect the relevant files (because the code may have moved since the course was written).
2. Generate a boilerplate file at the target path containing `# TODO`, `# HINT`, and `# CONCEPT` markers and `raise NotImplementedError(...)` calls.
3. Wait for you to fill in the gaps.
4. Review your code (correctness, conventions, edge cases) and ask the **checkpoint question** at the end.
5. Move on to the next lesson only after you can answer it.

You may skip ahead, repeat lessons, or follow a custom path (see *Recommended Paths*).

---

## Prerequisites

- **Python 3.11+** (3.12 recommended; CI matrix in Module 5 covers both)
- **Node 20+** (for the React frontend in [web/](web/))
- **git** with this repo cloned
- **Docker Desktop** (only required from Module 6 onward)
- A working `.env` based on [.env.example](.env.example) — only needed if you want to hit a real ServiceNow dev instance. Most lessons use fixtures from [data/](data/), so a real instance is optional.

---

## The `automation-teacher` Learning Contract

Every lesson follows these rules from [.claude/skills/automation-teacher/SKILL.md](.claude/skills/automation-teacher/SKILL.md):

1. **Inspect before instructing** — Claude re-reads the target file before generating boilerplate so the lesson tracks the live code.
2. **Boilerplate + gaps** — every lesson produces a runnable skeleton with `# TODO` markers; nothing important is written for you.
3. **Explain the why** — every concept comes with a 2–4 sentence reason it exists, not just a how-to.
4. **Checkpoint question** — every lesson ends with one question you must answer in your own words.
5. **Feedback loop** — at the end of each module, Claude reviews your work against repo conventions and asks 3 reflection questions.

### Gap marker format

Every gap in a generated lesson file looks like this:

```python
# TODO: <what to do>
# HINT: <where to look or which existing pattern applies>
# CONCEPT: <the learning objective this practices>
raise NotImplementedError("Complete this section")
```

Reference blocks (code you should read but not change) look like this:

```python
# REFERENCE: This pattern mirrors how scripts/run_diagnostics.py loads priority folders.
# You don't need to change this — just understand it before moving on.
```

### Difficulty levels

- **Level 1 — Copy & Understand**: 1–2 small gaps. Used when introducing a new concept.
- **Level 2 — Guided Build**: ~50% of the logic missing. Used to practice a familiar concept.
- **Level 3 — Minimal Scaffold**: only signatures + docstrings. Used to consolidate.

---

## Repo-Specific Constraints (Baked Into Every Lesson)

These are absolute rules for AutoflowIT, taken from [CLAUDE.md](CLAUDE.md) and the conventions found in [scripts/run_diagnostics.py](scripts/run_diagnostics.py):

1. **Never hardcode incident numbers.** Discover them by scanning `data/extractions/priority_*` folders.
2. **Functional style by default.** No new classes unless the file you are editing already uses them.
3. **`print()` for console output**, with `━` divider lines — until Module 4 Lesson 6 introduces `logging`.
4. **Priority-folder layout** (`priority_1_critical`, `priority_2_high`, …) is preserved by all I/O.
5. **UTF-8 + Windows safety**: every new script starts with `sys.stdout.reconfigure(encoding='utf-8', errors='replace')`.
6. **ServiceNow safety**: never post customer-visible comments. Work notes only.
7. **Never auto-resolve P1, P2, or Security incidents** — Module 5 CI gates and Module 9 mutation tests assert this invariant.

---

## Recommended Paths

Pick the path that matches your goal. Each path tells you which modules to run and in what order.

| Goal | Path |
|---|---|
| Stop breaking the pipeline on refactors | Module 1 → 2 → 5 |
| Add CI so every PR runs extraction smoke tests | Module 1 → 5 → 6 |
| Automate ServiceNow UI scraping as a fallback | Module 3 → 4 |
| Containerize and ship the agent | Module 6 → 8 → 5 |
| Test the React dashboard end-to-end | Module 1 → 7 |
| Full treatment (everything) | 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 |

---

## Module Index

| # | Module | Lessons | Anchor file in repo |
|---|---|---|---|
| 1 | Unit Testing Fundamentals | 10 | [scripts/run_diagnostics.py](scripts/run_diagnostics.py) |
| 2 | Integration Testing | 10 | [scripts/extract_ticket.py](scripts/extract_ticket.py) |
| 3 | Browser & UI Automation | 10 | (new) `scripts/browser/` |
| 4 | Task Automation & Scripting | 10 | (new) `scripts/cli.py`, `scripts/run_all.sh` |
| 5 | CI/CD Pipelines | 10 | (new) `.github/workflows/ci.yml` |
| 6 | Containerization | 10 | (new) `Dockerfile`, `docker-compose.yml` |
| 7 | End-to-End Testing | 10 | [web/](web/) |
| 8 | Infrastructure & Environment Automation | 10 | (new) `Makefile`, `compose.*.yml` |
| 9 | Advanced Testing Patterns | 10 | [scripts/run_confidence_scoring.py](scripts/run_confidence_scoring.py) |

---

# Module 1 — Unit Testing Fundamentals

**Why this module matters for AutoflowIT:** There is no `tests/` folder today. Pure helper functions in [scripts/run_diagnostics.py](scripts/run_diagnostics.py) (`_display_val`, `_derive_*`, `_parse_*`) are the safest place to land your first tests because they have no I/O. Once they are covered, every later refactor across the 5-stage pipeline becomes safer.

**Prerequisites:** none.

**Tools installed in this module:**

```bash
python -m pip install pytest==8.* pytest-cov==5.*
# add the same lines to a new requirements-dev.txt
```

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | Anatomy of a test | `tests/unit/test_display_val.py` | 1 |
| 2 | First pytest run | `pytest.ini` | 1 |
| 3 | Naming & file layout | `tests/unit/` mirror | 1 |
| 4 | Assertions | `tests/unit/test_derive_primary_ci.py` | 2 |
| 5 | Parameterized tests | `tests/unit/test_parse_priority.py` | 2 |
| 6 | Test isolation | `tests/unit/test_isolation_demo.py` | 2 |
| 7 | Mocking `requests.get` | `tests/unit/test_extract_ticket_http.py` | 2 |
| 8 | Fixtures: temp dirs | `tests/unit/conftest.py` | 2 |
| 9 | Coverage report | `tests/unit/test_resolution_plan.py` | 3 |
| 10 | Edge cases | `tests/unit/test_edge_cases.py` | 3 |

---

## Lesson 1.1 — Anatomy of a Test (Arrange / Act / Assert)

**Concept.** A unit test is a small function that locks down the behavior of *one* other function. Every good unit test has three parts: **Arrange** (set up inputs), **Act** (call the function), **Assert** (check the result). If a test mixes these up, it stops being a clear specification of behavior.

**Analogy.** Think of a test like a science experiment — you set up the apparatus, run it once, and write down what happened. A test that does five things at once is a worse experiment.

**Target file:** `tests/unit/test_display_val.py` — testing `scripts/run_diagnostics.py::_display_val`.

**Level:** 1.

**TODO gaps you will fill:**
- Arrange: a sample value (`None`, `""`, `"hello"`).
- Act: call `_display_val(value)`.
- Assert: the expected display string.

**How to run it:**
```bash
python -m pytest tests/unit/test_display_val.py -v
```

**Checkpoint question:** Why is "Arrange / Act / Assert" useful even when the test could fit on one line?

---

## Lesson 1.2 — First Pytest Run

**Concept.** `pytest` discovers tests by walking the working directory looking for files matching `test_*.py` and functions starting with `test_`. A `pytest.ini` (or `pyproject.toml [tool.pytest.ini_options]`) lets you control discovery roots, markers, and CLI defaults.

**Target file:** `pytest.ini` at repo root.

**Level:** 1.

**TODO gaps you will fill:**
- `testpaths = tests`
- `addopts = -ra --strict-markers`
- A first custom marker (`slow`) you'll use later in Module 9.

**How to run it:**
```bash
python -m pytest
```

**Checkpoint question:** What does `--strict-markers` protect you from on a fast-moving repo?

---

## Lesson 1.3 — Test Naming and File Layout

**Concept.** Test files mirror source files 1:1 so you can find a test from the source (and vice versa) without thinking. For AutoflowIT that means: `scripts/run_diagnostics.py` → `tests/unit/test_run_diagnostics.py`.

**Target file:** `tests/unit/__init__.py`, plus a stub `tests/unit/test_run_diagnostics.py`.

**Level:** 1.

**TODO gaps you will fill:**
- Create the empty `__init__.py`.
- Create a `test_smoke()` that imports `scripts.run_diagnostics` without error.

**How to run it:**
```bash
python -m pytest tests/unit -v
```

**Checkpoint question:** Why is "imports without error" a meaningful first test even though it asserts almost nothing?

---

## Lesson 1.4 — Assertions

**Concept.** Beyond `assert x == y`, pytest gives you `pytest.raises()` for expected exceptions, `pytest.approx()` for floats, and rich diff output on equality failures. You will use all three across the pipeline.

**Target file:** `tests/unit/test_derive_primary_ci.py` — testing `_derive_primary_ci` from [scripts/run_diagnostics.py](scripts/run_diagnostics.py).

**Level:** 2.

**TODO gaps you will fill:**
- Equality assertion: full CI dict in, expected name out.
- `pytest.raises(KeyError)` (or whichever exception applies) on malformed input.
- A truthiness assertion on the "fallback display" branch.

**How to run it:**
```bash
python -m pytest tests/unit/test_derive_primary_ci.py -v
```

**Checkpoint question:** When should you assert on an exception type instead of its message string?

---

## Lesson 1.5 — Parameterized Tests

**Concept.** `@pytest.mark.parametrize` lets one test function run against many inputs without copy-paste. The signal-to-noise ratio of your test file goes way up.

**Target file:** `tests/unit/test_parse_priority.py` — testing `_parse_priority` from `run_diagnostics.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A parametrize list of `(raw_value, expected_priority_int)` covering: `"1 - Critical"`, `"2"`, `"  3  "`, `None`, `"garbage"`.
- The single test body that calls `_parse_priority` and asserts.

**How to run it:**
```bash
python -m pytest tests/unit/test_parse_priority.py -v
```

**Checkpoint question:** Why does parametrize fail loudly per-case instead of bailing out on the first bad input?

---

## Lesson 1.6 — Test Isolation

**Concept.** Tests must not depend on each other. If test A reads a file written by test B, the order they run in starts to matter, and `pytest -k` becomes a debugging nightmare. The fix is fixtures with explicit setup and teardown.

**Target file:** `tests/unit/test_isolation_demo.py` — deliberately demonstrates and then fixes a shared-state bug against a fake `data/extractions/priority_3_moderate/` folder.

**Level:** 2.

**TODO gaps you will fill:**
- A "bad" test that mutates a module-level list.
- A "good" version using a fresh fixture per call.
- An assertion that proves order-independence.

**How to run it:**
```bash
python -m pytest tests/unit/test_isolation_demo.py -v
python -m pytest tests/unit/test_isolation_demo.py -v -p no:randomly  # also try a random order
```

**Checkpoint question:** Why is "the test passes when run alone but fails in the suite" the worst possible failure mode?

---

## Lesson 1.7 — Mocking `requests.get`

**Concept.** `unittest.mock.patch` replaces a real dependency with a stand-in for the duration of one test. For AutoflowIT this is how you test the ServiceNow REST client in [scripts/extract_ticket.py](scripts/extract_ticket.py) without hitting the network.

**Target file:** `tests/unit/test_extract_ticket_http.py`.

**Level:** 2.

**TODO gaps you will fill:**
- `patch("scripts.extract_ticket.requests.get")` decorator.
- A `MagicMock` return value with `.json.return_value = {...}` matching ServiceNow's shape.
- An assertion on the URL the function actually called.

**How to run it:**
```bash
python -m pytest tests/unit/test_extract_ticket_http.py -v
```

**Checkpoint question:** Why patch `scripts.extract_ticket.requests.get` instead of `requests.get` directly?

---

## Lesson 1.8 — Fixtures and Temp Dirs

**Concept.** `tmp_path` is a built-in pytest fixture that gives you a unique temporary directory per test, automatically cleaned up. You use it to simulate the `data/extractions/priority_*/` layout without touching real data.

**Target file:** `tests/unit/conftest.py` (shared fixtures) plus a new test using one.

**Level:** 2.

**TODO gaps you will fill:**
- A `seed_extractions` fixture that builds a fake `priority_3_moderate/INC0099999.json` under `tmp_path`.
- A test that asks `run_resolution_plan` to scan `tmp_path` and assert it sees one incident.

**How to run it:**
```bash
python -m pytest tests/unit -v
```

**Checkpoint question:** Why `tmp_path` instead of `tempfile.mkdtemp()` directly?

---

## Lesson 1.9 — Coverage Reporting

**Concept.** Coverage tells you which lines ran during the test suite. It does **not** tell you whether those lines are correct — but a 0% line is definitely untested. Use coverage as a "where to look" map, not a goal.

**Target file:** `tests/unit/test_resolution_plan.py` — covering [scripts/run_resolution_plan.py](scripts/run_resolution_plan.py).

**Level:** 3.

**TODO gaps you will fill:**
- A test for the happy path (one incident, plan written).
- A test for the "no candidates" branch.
- A coverage command in the lesson README that targets just this file.

**How to run it:**
```bash
python -m pytest --cov=scripts.run_resolution_plan --cov-report=term-missing tests/unit/test_resolution_plan.py
```

**Checkpoint question:** What does it mean when a line has coverage but the function it lives in still has a bug?

---

## Lesson 1.10 — Edge Cases and Boundary Conditions

**Concept.** The interesting bugs live at boundaries: empty lists, missing keys, out-of-range priorities, malformed JSON. A unit test suite that only exercises the happy path is theater.

**Target file:** `tests/unit/test_edge_cases.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A test that loads a JSON file missing `ci_profile` and asserts a graceful fallback.
- A test that loads a file with a string where an int is expected.
- A test that asserts the pipeline does **not** crash on an empty `priority_5_planning/` folder.

**How to run it:**
```bash
python -m pytest tests/unit/test_edge_cases.py -v
```

**Checkpoint question:** Of the three edge cases above, which is most likely to actually appear in production data, and why?

---

### Module 1 Reflection

1. Looking at [scripts/run_diagnostics.py](scripts/run_diagnostics.py), which functions are *easy* to test (pure helpers) and which are *hard* (touch the filesystem)?
2. If you had to delete 80% of your tests, which 20% would you keep, and why?
3. What's the difference between a coverage gap and a *risk* gap?

---

# Module 2 — Integration Testing

**Why this module matters for AutoflowIT:** The pipeline is five scripts that pass JSON to each other through `data/`. Unit tests can't catch a stage-1 → stage-2 schema drift, but integration tests can. This is the module that protects you from the most painful real-world breakage in this repo.

**Prerequisites:** Module 1 lessons 1–8.

**Tools installed:**

```bash
python -m pip install responses==0.25.* freezegun==1.5.* factory-boy==3.3.*
```

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | Unit vs integration boundary | `tests/integration/README.md` | 1 |
| 2 | HTTP mocking with `responses` | `tests/integration/test_servicenow_client.py` | 2 |
| 3 | Stage-1 integration test | `tests/integration/test_extract_ticket_pipeline.py` | 2 |
| 4 | Mock vs real OpenRouter | `tests/integration/test_openrouter_call.py` | 2 |
| 5 | Contract test for extraction JSON | `tests/integration/test_extraction_contract.py` | 2 |
| 6 | Factory pattern for incidents | `tests/factories/incident_factory.py` | 2 |
| 7 | LanceDB monkeypatch | `tests/integration/test_knowledge_search.py` | 3 |
| 8 | tmp_path for `data/extractions/` | `tests/integration/test_priority_folders.py` | 2 |
| 9 | Seeding `priority_*` folders | `tests/integration/conftest.py` | 2 |
| 10 | Keep the suite under 10s | `tests/integration/test_speed.py` | 3 |

---

## Lesson 2.1 — Where Unit Stops and Integration Starts

**Concept.** A unit test exercises one function in isolation. An integration test exercises the *seam* between two units — usually the place where data is encoded, written, and decoded. For AutoflowIT, the seams are the JSON files in `data/`.

**Target file:** `tests/integration/README.md` — a short page documenting the seams in this repo.

**Level:** 1.

**TODO gaps you will fill:**
- List the 5 stages and which JSON file each writes.
- Mark which seams are "type-checked" (none, today) vs "schema-checked" (none, today).
- Note the cost of each integration test (network, embedding compute, LLM tokens).

**How to run it:** N/A — this lesson produces docs, not tests.

**Checkpoint question:** Which seam in AutoflowIT is most likely to silently break, and how would you notice?

---

## Lesson 2.2 — HTTP Mocking with `responses`

**Concept.** The `responses` library intercepts every `requests` call inside a test and serves a canned reply. It is sharper than `unittest.mock` here because it asserts the URL and method, not just that *something* was called.

**Target file:** `tests/integration/test_servicenow_client.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `@responses.activate` decorator on the test.
- A `responses.add(GET, "https://your-instance/api/now/table/incident/...", json={...}, status=200)` call.
- An assertion that the parsed `Incident` object has the right `number` and `priority`.

**How to run it:**
```bash
python -m pytest tests/integration/test_servicenow_client.py -v
```

**Checkpoint question:** Why is asserting on the requested URL inside the mock more valuable than asserting only on the parsed result?

---

## Lesson 2.3 — Stage-1 Integration Test

**Concept.** This test runs `extract_ticket.py` end-to-end against a fake ServiceNow and asserts that a JSON file appears in the right `priority_*` folder under `tmp_path`. It is the smallest possible "real" pipeline run.

**Target file:** `tests/integration/test_extract_ticket_pipeline.py`.

**Level:** 2.

**TODO gaps you will fill:**
- Combine `responses` (Lesson 2.2) with `tmp_path` (Lesson 1.8).
- Call the script's `main()` (or the highest-level pure function).
- Assert the file exists, the JSON parses, and the priority folder matches the input priority.

**How to run it:**
```bash
python -m pytest tests/integration/test_extract_ticket_pipeline.py -v
```

**Checkpoint question:** Why is testing the *file path* important, not just the file contents?

---

## Lesson 2.4 — Mock vs Real OpenRouter

**Concept.** Hitting OpenRouter in tests costs real money and is non-deterministic. Mocking it removes those problems but also removes the chance to catch genuine API drift. The right answer is "mock by default, real once a day in CI."

**Target file:** `tests/integration/test_openrouter_call.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A mock-mode test that patches `openrouter_api_call.requests.post`.
- A real-mode test gated by `@pytest.mark.skipif(not os.getenv("OPENROUTER_API_KEY"), ...)` and `@pytest.mark.slow`.
- A comment in the file documenting the dollar cost of one real run.

**How to run it:**
```bash
python -m pytest tests/integration/test_openrouter_call.py -v               # mock only
python -m pytest tests/integration/test_openrouter_call.py -v -m slow       # real (needs key)
```

**Checkpoint question:** What's the failure mode of *only* mocking the LLM, and what's the failure mode of *only* hitting the real one?

---

## Lesson 2.5 — Contract Test for Extraction JSON

**Concept.** A contract test pins the *shape* of data crossing a seam. If a future refactor renames `ci_profile` to `ci`, this test fails immediately, before stage 3 silently produces nonsense.

**Target file:** `tests/integration/test_extraction_contract.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `REQUIRED_TOP_LEVEL_KEYS` list.
- A scan of every file under a tmp `data/extractions/priority_*` folder.
- An assertion that every required key is present.

**How to run it:**
```bash
python -m pytest tests/integration/test_extraction_contract.py -v
```

**Checkpoint question:** Why is a contract test more durable than asserting the full JSON structure key-by-key?

---

## Lesson 2.6 — Factory Pattern for Incidents

**Concept.** A factory builds realistic test data with sensible defaults that you can override per test. `factory_boy` plus `Faker` is the standard combo.

**Target file:** `tests/factories/incident_factory.py`.

**Level:** 2.

**TODO gaps you will fill:**
- An `IncidentFactory` with defaults for `number`, `priority`, `short_description`, `cmdb_ci`.
- A `WithCriticalCIProfile` trait.
- A test using both.

**How to run it:**
```bash
python -m pytest tests/integration -v
```

**Checkpoint question:** Why do factories often produce *realistic* values (Faker) instead of `"test1"`, `"test2"`, …?

---

## Lesson 2.7 — Monkeypatching LanceDB

**Concept.** A real LanceDB query downloads a sentence-transformers model and reads vectors from disk. Slow, flaky in CI, and irrelevant to most tests. `monkeypatch` lets you swap the search function for a hand-built result list.

**Target file:** `tests/integration/test_knowledge_search.py` — covering [scripts/run_knowledge_search.py](scripts/run_knowledge_search.py).

**Level:** 3.

**TODO gaps you will fill:**
- A `fake_search(query, k)` returning a deterministic list of dicts.
- `monkeypatch.setattr("scripts.knowledge_common.search_knowledge_base", fake_search)`.
- An assertion that the rest of the pipeline composes the candidates correctly.

**How to run it:**
```bash
python -m pytest tests/integration/test_knowledge_search.py -v
```

**Checkpoint question:** Why is `monkeypatch` automatically reverted at the end of the test, and why does that matter?

---

## Lesson 2.8 — `tmp_path` for `data/extractions/`

**Concept.** Pipeline tests must never read or write the real `data/` tree. `tmp_path` plus a small "config override" pattern lets you redirect every script at a sandbox.

**Target file:** `tests/integration/test_priority_folders.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A fixture that builds `tmp_path/data/extractions/priority_1_critical/INC0000001.json`.
- A test that runs the discovery function (no hardcoded incident numbers — discover from disk).
- An assertion on the recovered priority folder.

**How to run it:**
```bash
python -m pytest tests/integration/test_priority_folders.py -v
```

**Checkpoint question:** How does this test enforce the CLAUDE.md rule "never hardcode incident numbers"?

---

## Lesson 2.9 — Seeding Priority Folders via `conftest.py`

**Concept.** Shared fixtures live in `conftest.py` and are auto-discovered by pytest. A `seeded_data_tree` fixture saves every later test from re-building the same scaffolding.

**Target file:** `tests/integration/conftest.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `seeded_data_tree` fixture that creates one incident in each priority folder.
- A `seeded_critical_only` variant.
- A test in another file that requests `seeded_data_tree` and proves it works.

**How to run it:**
```bash
python -m pytest tests/integration -v
```

**Checkpoint question:** When should a fixture live in `conftest.py` versus directly in the test file?

---

## Lesson 2.10 — Keeping the Suite Under 10 Seconds

**Concept.** A slow integration suite stops getting run, which is the worst outcome. The fix is a deliberate budget: total wall-clock under 10s for the integration tier; anything slower goes to a `slow` marker that runs only nightly.

**Target file:** `tests/integration/test_speed.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A test that times the whole integration suite using `pytest --durations=10` interpretation.
- A guard test that fails if any individual integration test takes more than 1 second.
- A note in the lesson on why budgets work better than aspirations.

**How to run it:**
```bash
python -m pytest tests/integration --durations=10
```

**Checkpoint question:** What is the actual cost (in dev-hours per week) of an integration suite that takes 60 seconds instead of 10?

---

### Module 2 Reflection

1. Which seam in the pipeline is now safest to refactor, and which is still scariest?
2. Where does mocking *help* you and where does it *hide* breakage?
3. If you could run only one test in CI, which would it be and why?

---

# Module 3 — Browser & UI Automation

**Why this module matters for AutoflowIT:** The ServiceNow REST API does not expose every field on every form; sometimes the only way to read or write a value is the UI. Vendor KB portals also need scraping for the knowledge index. This module gives you a controlled, retry-able way to do that without flakiness.

**Prerequisites:** Module 1 lessons 1–3 (so you can write tests for the scrapers).

**Tools installed:**

```bash
python -m pip install playwright==1.48.* pytest-playwright==0.5.*
python -m playwright install chromium
```

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | Driver setup, first page load | `scripts/browser/login_servicenow.py` | 1 |
| 2 | Selectors: CSS, XPath, role | `scripts/browser/selectors_demo.py` | 1 |
| 3 | Extracting text and attributes | `scripts/browser/scrape_incident_form.py` | 2 |
| 4 | Headless vs headed | `scripts/browser/run_modes.py` | 1 |
| 5 | Explicit waits for dynamic DOM | `scripts/browser/wait_patterns.py` | 2 |
| 6 | Pagination on KB list | `scripts/browser/scrape_kb_list.py` | 2 |
| 7 | Sessions and cookies | `scripts/browser/session_reuse.py` | 2 |
| 8 | Retry & resilience decorator | `scripts/browser/retry.py` | 3 |
| 9 | Screenshots on failure | `scripts/browser/screenshots.py` | 2 |
| 10 | Headless in CI | `.github/workflows/browser.yml` (stub) | 3 |

---

## Lesson 3.1 — Driver Setup, First Page Load

**Concept.** Playwright bundles its own browser binaries so you don't fight Chrome version drift. A browser instance gives you a `context` (cookies/storage) which gives you a `page` (the actual tab).

**Target file:** `scripts/browser/login_servicenow.py`.

**Level:** 1.

**TODO gaps you will fill:**
- Read `SERVICENOW_INSTANCE_URL` from `.env`.
- Launch chromium, open a context, open a page, navigate to the login URL.
- Print the page title.

**How to run it:**
```bash
python scripts/browser/login_servicenow.py
```

**Checkpoint question:** Why does Playwright separate `context` from `page`, and when would you want two contexts in one script?

---

## Lesson 3.2 — Selectors: CSS, XPath, ARIA Roles

**Concept.** A locator strategy is a contract with the page's authors. CSS is fast and readable. XPath is powerful but brittle. ARIA roles (`get_by_role("button", name="Save")`) survive visual redesigns best.

**Target file:** `scripts/browser/selectors_demo.py`.

**Level:** 1.

**TODO gaps you will fill:**
- One CSS-selector lookup.
- One XPath lookup for the same element.
- One role-based lookup for the same element.
- A comment ranking them by stability for ServiceNow.

**How to run it:**
```bash
python scripts/browser/selectors_demo.py
```

**Checkpoint question:** ServiceNow ships UI updates often. Which selector strategy survives those updates best, and why?

---

## Lesson 3.3 — Extracting Text and Attributes from an Incident Form

**Concept.** Once you have a locator, `.inner_text()` gives you the visible text and `.get_attribute("value")` gives you the form value. They are different — and on ServiceNow forms the *attribute* is usually the one you want.

**Target file:** `scripts/browser/scrape_incident_form.py`.

**Level:** 2.

**TODO gaps you will fill:**
- Discover an incident number from `data/extractions/priority_*` (no hardcoding).
- Open the incident form.
- Extract: short description, priority dropdown value, assignment group.
- Save to `data/browser_scrapes/<incident>.json`.

**How to run it:**
```bash
python scripts/browser/scrape_incident_form.py
```

**Checkpoint question:** Why might `.inner_text()` and `.get_attribute("value")` differ on the same input element?

---

## Lesson 3.4 — Headless vs Headed for Debugging

**Concept.** Headed mode (visible browser) is slow but priceless when a selector mysteriously misses. Headless is the default for unattended runs and CI. A flag — not a code change — decides which.

**Target file:** `scripts/browser/run_modes.py`.

**Level:** 1.

**TODO gaps you will fill:**
- A `--headed` CLI flag.
- A printout of the chosen mode.
- A 1-line use of `slow_mo` in headed mode.

**How to run it:**
```bash
python scripts/browser/run_modes.py --headed
```

**Checkpoint question:** Why does headed mode often *find* bugs that headless misses, even when both run the same code?

---

## Lesson 3.5 — Explicit Waits for Dynamic DOM

**Concept.** ServiceNow's UI is JS-rendered, so the element you want often does not exist when the page first loads. `page.wait_for_selector(...)` and `expect(locator).to_be_visible()` give you deterministic, timeout-bounded waits — much better than `time.sleep()`.

**Target file:** `scripts/browser/wait_patterns.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `wait_for_selector` example with a 10-second timeout.
- A `expect(...).to_be_visible()` assertion.
- A deliberately broken test using `time.sleep()` to feel why it's worse.

**How to run it:**
```bash
python scripts/browser/wait_patterns.py
```

**Checkpoint question:** Why is `time.sleep(2)` strictly worse than `wait_for_selector(..., timeout=2000)`?

---

## Lesson 3.6 — Pagination on a KB List

**Concept.** A list page that shows 20 of 200 needs an explicit pagination loop. The pattern: scrape current page, look for "next", click it, wait for the new page, repeat. Stop when "next" is missing or disabled.

**Target file:** `scripts/browser/scrape_kb_list.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `scrape_current_page()` function.
- A `go_next()` returning `True`/`False`.
- A `while True: ... break` orchestration loop.
- Save results into `data/lancedb_kb_raw/`.

**How to run it:**
```bash
python scripts/browser/scrape_kb_list.py
```

**Checkpoint question:** What stops your loop from running forever if the "next" button never disables?

---

## Lesson 3.7 — Sessions and Cookies (Reuse Login)

**Concept.** Logging in for every test is slow and rate-limit-prone. Playwright lets you save the storage state to a JSON file once, then reload it in every later run.

**Target file:** `scripts/browser/session_reuse.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `save_state(path)` helper called after login.
- A `load_state(path)` helper that builds a context with `storage_state=path`.
- A test that proves the second run is logged in without entering credentials.

**How to run it:**
```bash
python scripts/browser/session_reuse.py
```

**Checkpoint question:** What's the security risk of committing the saved storage-state file, and how do you prevent it?

---

## Lesson 3.8 — Retry & Resilience Decorator

**Concept.** Browsers are flaky in ways that are nobody's fault: transient JS errors, slow network, UI animations. A retry decorator with exponential backoff hides the flakiness *without* hiding real failures (because it gives up eventually).

**Target file:** `scripts/browser/retry.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A `@retry(times=3, backoff=2.0)` decorator.
- A test that proves it retries on `PlaywrightTimeoutError` and *not* on `ValueError`.
- A use of the decorator on `scrape_incident_form()`.

**How to run it:**
```bash
python -m pytest tests/integration/test_browser_retry.py -v
```

**Checkpoint question:** Why retry only on specific exception types instead of "anything that fails"?

---

## Lesson 3.9 — Screenshots on Failure

**Concept.** When a browser test fails in CI you can't open a debugger. A screenshot at the moment of failure tells you instantly whether the page was even loaded. Save screenshots to `data/screenshots/<run_id>/`.

**Target file:** `scripts/browser/screenshots.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `try/except` around the scrape function.
- On exception: `page.screenshot(path=...)` and re-raise.
- A glob in the lesson README showing where to find them.

**How to run it:**
```bash
python scripts/browser/screenshots.py
```

**Checkpoint question:** Why re-raise the exception after capturing the screenshot instead of swallowing it?

---

## Lesson 3.10 — Run Headless in CI

**Concept.** A scraper that only works on your laptop is half a scraper. Module 5 builds the full CI; this lesson lays down a stub workflow that installs Playwright browsers and runs one of your scripts headless.

**Target file:** `.github/workflows/browser.yml` (stub — fully wired up in Module 5 Lesson 9).

**Level:** 3.

**TODO gaps you will fill:**
- An `actions/setup-python` step.
- `pip install` + `playwright install chromium --with-deps`.
- A `python scripts/browser/scrape_incident_form.py --smoke` step.

**How to run it:**
```bash
gh workflow run browser.yml --ref main
```

**Checkpoint question:** Why does `playwright install --with-deps` matter on Ubuntu CI runners?

---

### Module 3 Reflection

1. Which UI-only ServiceNow workflow did you discover during this module that the REST API can't reach?
2. Where did you choose `wait_for_selector` over `time.sleep` and what changed in test stability?
3. If a vendor portal added a new pagination style, which lesson's pattern would you reach for first?

---

# Module 4 — Task Automation & Scripting

**Why this module matters for AutoflowIT:** Today the 5 stages of the pipeline are run by hand. This module gives you a CLI, a scheduler, retries, rate limiting, structured logging, and a shell orchestrator — so the pipeline can run unattended on a schedule.

**Prerequisites:** Modules 1 and 2.

**Tools installed:**

```bash
python -m pip install typer==0.12.* "apscheduler==3.10.*" tenacity==9.0.* python-dotenv==1.0.*
```

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | Shell orchestration | `scripts/run_all.sh` | 1 |
| 2 | File system automation | `scripts/archive_old_extractions.py` | 2 |
| 3 | CSV/JSON data pipeline | `scripts/export_resolution_stats.py` | 2 |
| 4 | Schedule with APScheduler | `scripts/scheduler.py` | 2 |
| 5 | Secrets discipline | `.env.example` audit + `scripts/check_env.py` | 1 |
| 6 | Introduce `logging` | `scripts/_logging.py` | 2 |
| 7 | Idempotency | `scripts/build_knowledge_index.py` patch (lesson notes only) | 3 |
| 8 | Retry with backoff | `scripts/_retry.py` | 2 |
| 9 | Rate limiting | `scripts/_rate_limit.py` | 2 |
| 10 | CLI with `typer` | `scripts/cli.py` | 3 |

---

## Lesson 4.1 — Shell Orchestration

**Concept.** A 5-line shell script that runs the 5 pipeline stages in order is a 100x clarity improvement over 5 manual commands. It is also the simplest possible "scheduler".

**Target file:** `scripts/run_all.sh`.

**Level:** 1.

**TODO gaps you will fill:**
- `set -euo pipefail` at the top.
- One line per stage.
- A trailing `echo "✔ pipeline complete"`.

**How to run it:**
```bash
bash scripts/run_all.sh
```

**Checkpoint question:** What does each flag in `set -euo pipefail` actually protect against?

---

## Lesson 4.2 — File System Automation: Archive Old Extractions

**Concept.** `data/extractions/` will fill up over time. A small script that moves files older than N days into `data/extractions/_archive/<yyyy-mm>/` keeps the active set fast to scan.

**Target file:** `scripts/archive_old_extractions.py`.

**Level:** 2.

**TODO gaps you will fill:**
- Walk `data/extractions/priority_*`.
- For each file, compare `mtime` to a threshold.
- Move it preserving the priority sub-path.

**How to run it:**
```bash
python scripts/archive_old_extractions.py --older-than-days 30 --dry-run
```

**Checkpoint question:** Why is `--dry-run` the default first iteration of any file-moving script?

---

## Lesson 4.3 — CSV/JSON Data Pipeline: Export Resolution Stats

**Concept.** Read every `resolution_plans/**.json`, count decisions per category, write a CSV. This is a "data pipeline" in miniature: read, transform, write — the same shape as ETL anywhere.

**Target file:** `scripts/export_resolution_stats.py`.

**Level:** 2.

**TODO gaps you will fill:**
- Read step using `pathlib.Path.rglob`.
- Transform step counting `decision`, `category`, `priority`.
- Write step using `pandas.DataFrame.to_csv`.

**How to run it:**
```bash
python scripts/export_resolution_stats.py --out data/metrics/decisions.csv
```

**Checkpoint question:** Why use `pandas` here when `csv` from the standard library would work?

---

## Lesson 4.4 — Schedule with APScheduler

**Concept.** APScheduler runs functions on a cron-like schedule from inside a normal Python process. For AutoflowIT this is enough; you don't need a full job queue.

**Target file:** `scripts/scheduler.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `BlockingScheduler` instance.
- One job: run the extractor every weekday at 09:00.
- One job: re-index the KB every Sunday at 02:00.
- A graceful Ctrl-C handler.

**How to run it:**
```bash
python scripts/scheduler.py
```

**Checkpoint question:** When does APScheduler stop being enough and you need a real job queue (Celery/RQ)?

---

## Lesson 4.5 — Secrets Discipline

**Concept.** `.env.example` exists; `.env` is gitignored. The risk is *drift*: a new variable lands in `.env` without an entry in `.env.example`, and the next person to clone the repo can't run anything. This lesson writes a checker that fails loudly on drift.

**Target file:** `scripts/check_env.py`.

**Level:** 1.

**TODO gaps you will fill:**
- Read both files.
- Compare key sets.
- Exit non-zero if `.env.example` is missing any key from `.env` (or vice versa).

**How to run it:**
```bash
python scripts/check_env.py
```

**Checkpoint question:** Why fail the build on `.env.example` drift instead of just printing a warning?

---

## Lesson 4.6 — Introduce `logging`

**Concept.** `print()` is fine for one-off scripts. For scheduled runs you need timestamps, levels, structured output, and the ability to silence things. This is the lesson where AutoflowIT graduates from `print()` to `logging` — but only in *new* files; existing scripts keep their `print()` until a deliberate refactor.

**Target file:** `scripts/_logging.py` (a tiny shared setup helper).

**Level:** 2.

**TODO gaps you will fill:**
- A `get_logger(name)` helper.
- A formatter that includes timestamp + level + name.
- A note in the file: "do not import this from existing scripts; only new files."

**How to run it:**
```bash
python -c "from scripts._logging import get_logger; get_logger('demo').info('hello')"
```

**Checkpoint question:** Why does *partial* migration to `logging` (only new files) work better than a big-bang refactor of every existing script?

---

## Lesson 4.7 — Idempotency

**Concept.** An idempotent script can be run twice and produce the same result as running it once. Today, [scripts/build_knowledge_index.py](scripts/build_knowledge_index.py) may double-add entries on a re-run. The fix is a content hash + a "skip if exists" check.

**Target file:** `tests/integration/test_build_knowledge_index_idempotent.py` (the lesson is the *test*, not the patch — you'll patch the script during the lesson).

**Level:** 3.

**TODO gaps you will fill:**
- A test that calls the indexer twice on the same input.
- An assertion that the row count is identical after both runs.
- The minimal patch in `build_knowledge_index.py` to make it pass (under Claude's review).

**How to run it:**
```bash
python -m pytest tests/integration/test_build_knowledge_index_idempotent.py -v
```

**Checkpoint question:** Why is "idempotent" almost always cheaper than "exactly once"?

---

## Lesson 4.8 — Retry with Exponential Backoff

**Concept.** ServiceNow occasionally returns 500s. A retry with backoff hides the noise without hiding the signal. `tenacity` is the cleanest library for this in Python.

**Target file:** `scripts/_retry.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `@retry(stop=stop_after_attempt(5), wait=wait_exponential(...))` decorator.
- Apply it to a wrapper around `requests.get`.
- A unit test that mocks failures and asserts the retry count.

**How to run it:**
```bash
python -m pytest tests/unit/test_retry.py -v
```

**Checkpoint question:** Why is exponential backoff better than fixed-interval retry against a struggling API?

---

## Lesson 4.9 — Rate Limiting

**Concept.** ServiceNow REST has a default 60 requests/minute cap per user. A rate limiter that sleeps just enough between calls is much better than learning the cap by getting 429'd.

**Target file:** `scripts/_rate_limit.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A token-bucket helper (or a `min_interval_seconds` sleep).
- Apply it to the ServiceNow client.
- A test that the limiter forces 60 calls to take ≥ 60 seconds (use `freezegun`).

**How to run it:**
```bash
python -m pytest tests/unit/test_rate_limit.py -v
```

**Checkpoint question:** Why use `freezegun` instead of actually sleeping in this test?

---

## Lesson 4.10 — CLI with `typer`

**Concept.** A CLI is a discoverable contract for the pipeline. `typer` gives you `--help`, autocomplete, and type-checked args for free. The end state: `python scripts/cli.py extract --priority 3` runs stage 1.

**Target file:** `scripts/cli.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A `typer.Typer()` app.
- Sub-commands: `extract`, `search`, `diagnose`, `score`, `plan`, `all`.
- Each command calls into the existing script's main function (no logic copy).

**How to run it:**
```bash
python scripts/cli.py --help
python scripts/cli.py extract --priority 3
```

**Checkpoint question:** Why should `cli.py` import from each pipeline script instead of duplicating logic?

---

### Module 4 Reflection

1. Which manual step did the new CLI eliminate that you felt most often?
2. Where did rate-limiting + retry combine to make a flaky run reliable?
3. Do any *existing* scripts now want to migrate to `logging`? Which would you do first?

---

# Module 5 — CI/CD Pipelines

**Why this module matters for AutoflowIT:** There is zero CI today. Every lesson here produces a real workflow file that protects the pipeline from regressions. By the end of the module, every PR runs your unit + integration tests, lints, and uploads a coverage report.

**Prerequisites:** Modules 1, 2, and (ideally) 4.

**Tools installed:** GitHub Actions only — no local install required. `ruff` for the linting lessons:

```bash
python -m pip install ruff==0.6.*
```

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | First workflow | `.github/workflows/ci.yml` | 1 |
| 2 | Pytest matrix | `.github/workflows/ci.yml` (extend) | 2 |
| 3 | Cache pip + models | `.github/workflows/ci.yml` (extend) | 2 |
| 4 | `ruff` lint gate | `.github/workflows/ci.yml` (extend) + `ruff.toml` | 2 |
| 5 | Multi-OS matrix | `.github/workflows/ci.yml` (extend) | 2 |
| 6 | Secrets in CI | `.github/workflows/ci.yml` (extend) | 2 |
| 7 | Artifacts | `.github/workflows/ci.yml` (extend) | 2 |
| 8 | Branch protection | (settings note) | 1 |
| 9 | Deploy frontend | `.github/workflows/deploy-web.yml` | 3 |
| 10 | Rollback strategy | `.github/workflows/rollback.yml` | 3 |

---

## Lesson 5.1 — First Workflow

**Concept.** A GitHub Actions workflow is a YAML file under `.github/workflows/` that runs steps on triggers (push, PR). The minimum useful one: checkout, set up Python, run pytest.

**Target file:** `.github/workflows/ci.yml`.

**Level:** 1.

**TODO gaps you will fill:**
- `on: [push, pull_request]`.
- `jobs.test.steps`: checkout → setup-python → install → pytest.

**How to run it:** Push to a branch and open a PR; the workflow runs automatically.

**Checkpoint question:** Why run on both `push` and `pull_request`?

---

## Lesson 5.2 — Pytest Matrix

**Concept.** A matrix runs the same job across multiple Python versions. AutoflowIT's user is on Windows, so the matrix should include 3.11 and 3.12 to cover plausible deployment targets.

**Target file:** `.github/workflows/ci.yml` (extend).

**Level:** 2.

**TODO gaps you will fill:**
- A `strategy.matrix.python-version: ["3.11", "3.12"]`.
- A `${{ matrix.python-version }}` substitution in `setup-python`.

**How to run it:** Push and watch two parallel jobs.

**Checkpoint question:** What kind of bug does a Python-version matrix catch that your local tests can't?

---

## Lesson 5.3 — Cache Pip and Models

**Concept.** `pip install` and the first sentence-transformers download dominate CI runtime. `actions/cache` saves them between runs.

**Target file:** `.github/workflows/ci.yml` (extend).

**Level:** 2.

**TODO gaps you will fill:**
- An `actions/cache` block keyed on `requirements.txt`.
- A second cache block for `~/.cache/huggingface`.

**How to run it:** Push twice; second run is much faster.

**Checkpoint question:** What invalidates each cache, and why is keying on `requirements.txt` correct?

---

## Lesson 5.4 — Ruff Lint Gate

**Concept.** A linter catches the bugs you would catch in code review on autopilot. `ruff` is fast enough that you'll actually run it. A separate CI job means lint failures don't mask test failures (or vice versa).

**Target file:** `ruff.toml` plus a new lint job in `ci.yml`.

**Level:** 2.

**TODO gaps you will fill:**
- A `ruff.toml` selecting `E`, `F`, `I` rules.
- A lint job: checkout → install ruff → `ruff check .`.
- A `ruff format --check` in the same job.

**How to run it:**
```bash
ruff check .
```

**Checkpoint question:** Why is a separate lint job better than `pytest && ruff check` in one step?

---

## Lesson 5.5 — Multi-OS Matrix

**Concept.** AutoflowIT runs on Windows today. CI should at least try Ubuntu *and* Windows so a path-separator bug never reaches main.

**Target file:** `.github/workflows/ci.yml` (extend).

**Level:** 2.

**TODO gaps you will fill:**
- `runs-on: ${{ matrix.os }}`.
- `matrix.os: [ubuntu-latest, windows-latest]`.
- An `if: runner.os == 'Windows'` step that handles Windows-only quirks.

**How to run it:** Push and watch four parallel jobs (2 OSes × 2 Python).

**Checkpoint question:** Which AutoflowIT script is most likely to break on a clean Ubuntu runner, and why?

---

## Lesson 5.6 — Secrets in CI

**Concept.** Real ServiceNow credentials must never be in the repo. GitHub Actions secrets get injected as env vars in jobs that need them.

**Target file:** `.github/workflows/ci.yml` (extend).

**Level:** 2.

**TODO gaps you will fill:**
- A `env:` block referencing `secrets.SERVICENOW_INSTANCE_URL`, `SERVICENOW_USERNAME`, `SERVICENOW_PASSWORD`.
- A guarded test job that runs only if the secrets exist.
- A reminder comment: "never echo secrets".

**How to run it:** Add the secrets in repo settings, push, watch the guarded job pick them up.

**Checkpoint question:** What's the danger of `echo $SECRET` in a CI step, even briefly?

---

## Lesson 5.7 — Artifacts: Upload Test Reports

**Concept.** `actions/upload-artifact` saves files (coverage, screenshots, JUnit XML) for download from the workflow run page. Without this, debugging a CI failure is purely guesswork.

**Target file:** `.github/workflows/ci.yml` (extend).

**Level:** 2.

**TODO gaps you will fill:**
- `pytest --junitxml=report.xml --cov --cov-report=xml`.
- An `upload-artifact` step for both files.
- An `if: always()` so artifacts upload even on failure.

**How to run it:** Push and download the artifacts from the run.

**Checkpoint question:** Why `if: always()` matters specifically for failure debugging.

---

## Lesson 5.8 — Branch Protection

**Concept.** Branch protection rules block direct pushes to `main` and require CI to pass before merge. Without them, the rest of this module is theater.

**Target file:** No file — this is a GitHub repo settings change. The lesson outputs `docs/branch_protection.md` documenting it.

**Level:** 1.

**TODO gaps you will fill:**
- A short README explaining which rules to enable.
- A list of required status checks.
- A note on who can bypass and why (usually nobody).

**How to run it:** Settings → Branches → Add rule.

**Checkpoint question:** What is the *one* rule that gives you 80% of the benefit?

---

## Lesson 5.9 — Deploy Frontend to GitHub Pages

**Concept.** `web/` is a static React app once built. GitHub Pages can host the contents of `web/dist/` for free. This lesson wires up "merge to main → build → deploy" for the dashboard.

**Target file:** `.github/workflows/deploy-web.yml`.

**Level:** 3.

**TODO gaps you will fill:**
- A `setup-node` step.
- `npm ci && npm run build` in `web/`.
- An `actions/deploy-pages` step.

**How to run it:** Merge to main and watch the dashboard appear at the Pages URL.

**Checkpoint question:** Why deploy *only* on `main` instead of every branch?

---

## Lesson 5.10 — Rollback Strategy

**Concept.** The cheapest rollback is `git revert` + re-run CI. The lesson workflow gives you a one-click "redeploy this commit" button so a bad release can be undone in under five minutes.

**Target file:** `.github/workflows/rollback.yml`.

**Level:** 3.

**TODO gaps you will fill:**
- A `workflow_dispatch` trigger taking a commit SHA input.
- A checkout of that SHA.
- A redeploy step calling the same composite action as the normal deploy.

**How to run it:**
```bash
gh workflow run rollback.yml -f sha=<commit>
```

**Checkpoint question:** Why is `git revert` (a new commit) safer than `git reset` (rewriting history) for a rollback?

---

### Module 5 Reflection

1. Which CI gate caught the first real bug for you?
2. Where did the cache make the biggest time difference?
3. If you had to drop one job from CI to save time, which would it be and why?

---

# Module 6 — Containerization

**Why this module matters for AutoflowIT:** A Dockerfile is the path from "runs on Roee's laptop" to "runs anywhere". It also gives the React dashboard a clean way to read pipeline output via a shared volume.

**Prerequisites:** Module 4 (CLI exists), Module 5 (CI exists).

**Tools installed:** Docker Desktop. No Python deps.

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | First Dockerfile | `Dockerfile` | 1 |
| 2 | Build & tag | (lesson notes) | 1 |
| 3 | Layer cache | `Dockerfile` (extend) | 2 |
| 4 | Env vars at runtime | `Dockerfile` + run command | 2 |
| 5 | Compose: pipeline + web | `docker-compose.yml` | 2 |
| 6 | Volumes for LanceDB | `docker-compose.yml` (extend) | 2 |
| 7 | Internal networks | `docker-compose.yml` (extend) | 2 |
| 8 | Multi-stage build | `Dockerfile` (rewrite) | 3 |
| 9 | Build & push in CI | `.github/workflows/image.yml` | 3 |
| 10 | Full pipeline run in container | (lesson notes) | 3 |

---

## Lesson 6.1 — First Dockerfile

**Concept.** A Dockerfile is a recipe for a runnable image. Start from `python:3.12-slim`, copy the code, install deps, set the entrypoint to your CLI.

**Target file:** `Dockerfile`.

**Level:** 1.

**TODO gaps you will fill:**
- `FROM python:3.12-slim`.
- `WORKDIR /app`, `COPY . /app`, `RUN pip install -r requirements.txt`.
- `ENTRYPOINT ["python", "scripts/cli.py"]`.

**How to run it:**
```bash
docker build -t autoflowit:dev .
docker run --rm autoflowit:dev --help
```

**Checkpoint question:** Why `python:3.12-slim` instead of `python:3.12`?

---

## Lesson 6.2 — Build and Tag

**Concept.** Tags are how you distinguish versions of an image. `latest`, `dev`, semver, and commit-SHA all have their place.

**Target file:** Lesson notes only (`docs/lessons/6_2_tagging.md`).

**Level:** 1.

**TODO gaps you will fill:**
- A list of tag conventions and when to use each.
- A worked example: `docker tag autoflowit:dev autoflowit:$(git rev-parse --short HEAD)`.

**How to run it:**
```bash
docker images | grep autoflowit
```

**Checkpoint question:** Why never push `:latest` to a production registry?

---

## Lesson 6.3 — The Layer Cache

**Concept.** Docker caches layers top-down. Putting `COPY requirements.txt` and `pip install` *before* `COPY . /app` means a code-only change skips the slow install.

**Target file:** `Dockerfile` (rewrite from Lesson 6.1).

**Level:** 2.

**TODO gaps you will fill:**
- Reorder so `requirements.txt` is copied alone first.
- `pip install`.
- *Then* `COPY . /app`.

**How to run it:**
```bash
docker build -t autoflowit:dev .
# edit a Python file, rebuild, observe cached install
```

**Checkpoint question:** What invalidates the install layer specifically, and what does *not*?

---

## Lesson 6.4 — Env Vars at Runtime

**Concept.** Don't bake credentials into the image. Pass them at `docker run` time via `-e` or `--env-file`.

**Target file:** `Dockerfile` (add a placeholder `ENV`) plus a documented run command.

**Level:** 2.

**TODO gaps you will fill:**
- A non-secret `ENV PYTHONUNBUFFERED=1`.
- A documented `--env-file .env` invocation.
- A negative example showing why `ENV PASSWORD=...` is wrong.

**How to run it:**
```bash
docker run --rm --env-file .env autoflowit:dev extract --priority 3
```

**Checkpoint question:** What happens if you `docker history` an image that baked secrets into `ENV`?

---

## Lesson 6.5 — Compose: Pipeline + Web

**Concept.** `docker-compose.yml` describes multi-service local stacks. AutoflowIT needs at least two services: the Python pipeline and the React frontend.

**Target file:** `docker-compose.yml`.

**Level:** 2.

**TODO gaps you will fill:**
- A `pipeline` service from `Dockerfile`.
- A `web` service from `web/Dockerfile` (you'll write this in 6.5b inline).
- A shared `data` volume.

**How to run it:**
```bash
docker compose up --build
```

**Checkpoint question:** Why is `compose` the right tool here even though Kubernetes exists?

---

## Lesson 6.6 — Named Volume for LanceDB

**Concept.** `data/lancedb_kb` should outlive any container. A named volume gives you that persistence with a clean separation from the host filesystem.

**Target file:** `docker-compose.yml` (extend).

**Level:** 2.

**TODO gaps you will fill:**
- A top-level `volumes: lancedb_kb:`.
- A `volumes: - lancedb_kb:/app/data/lancedb_kb` mount in the pipeline service.
- A test: `docker compose down && docker compose up` and confirm the index survives.

**How to run it:** As above.

**Checkpoint question:** When would you *not* want a named volume here, and what would you use instead?

---

## Lesson 6.7 — Internal Networking

**Concept.** Compose builds a private network. Services reach each other by service name as hostname. `web` doesn't need a real URL for `pipeline`; `http://pipeline:8000` just works inside the network.

**Target file:** `docker-compose.yml` (extend).

**Level:** 2.

**TODO gaps you will fill:**
- A custom network name.
- A `depends_on` from `web` to `pipeline`.
- A note on which ports are *only* internal vs published to the host.

**How to run it:** As above.

**Checkpoint question:** Why should the pipeline's API port (if any) be internal-only by default?

---

## Lesson 6.8 — Multi-Stage Build

**Concept.** A multi-stage Dockerfile lets you do heavy work (build native deps) in a "builder" stage and copy only the artifacts into a tiny final image. Goal: < 400 MB.

**Target file:** `Dockerfile` (rewrite again).

**Level:** 3.

**TODO gaps you will fill:**
- A `FROM python:3.12 as builder` stage.
- A final `FROM python:3.12-slim` stage that copies the venv from the builder.
- A measurement of before/after image size.

**How to run it:**
```bash
docker build -t autoflowit:slim .
docker images autoflowit
```

**Checkpoint question:** Why is a smaller image valuable beyond just disk usage?

---

## Lesson 6.9 — Build & Push Image in CI

**Concept.** Module 5 runs tests; this lesson extends CI to build and push the image to GHCR (GitHub Container Registry) on every merge to main.

**Target file:** `.github/workflows/image.yml`.

**Level:** 3.

**TODO gaps you will fill:**
- `docker/login-action` against `ghcr.io`.
- `docker/build-push-action` with tags `latest` + commit SHA.
- A trigger only on `push` to `main`.

**How to run it:** Merge to main, watch GHCR fill up.

**Checkpoint question:** Why push to GHCR rather than Docker Hub?

---

## Lesson 6.10 — Full Pipeline Run in a Container

**Concept.** The proof that all of Module 6 worked is running the entire 5-stage pipeline against sample data inside the container, with results landing in the host's `data/` folder via the volume.

**Target file:** Lesson notes only (`docs/lessons/6_10_full_run.md`).

**Level:** 3.

**TODO gaps you will fill:**
- The exact `docker compose run pipeline all --priority 3` command.
- The expected files under `data/resolution_plans/priority_3_moderate/`.
- A small troubleshooting list (volumes, env, network).

**How to run it:** As above.

**Checkpoint question:** If the run fails, which of the four containerization concepts (image, env, volume, network) is the most likely culprit and how do you isolate it?

---

### Module 6 Reflection

1. How much did the multi-stage build shave off your image?
2. Which secret-handling mistake from Module 5 would now also bite you in Module 6, and where?
3. Where did the layer cache make local iteration noticeably faster?

---

# Module 7 — End-to-End Testing

**Why this module matters for AutoflowIT:** [web/](web/) has zero tests. An E2E test that loads a known resolution plan into the dashboard and asserts it renders correctly is the fastest way to gain confidence in the React side without rewriting it.

**Prerequisites:** Module 1 (test mindset), Module 6 (so you can run the app the same way CI will).

**Tools installed:**

```bash
cd web && npm install -D @playwright/test@1.48
npx playwright install chromium
```

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | Where E2E fits in the pyramid | `web/tests/e2e/README.md` | 1 |
| 2 | Install `@playwright/test` | `web/playwright.config.ts` | 1 |
| 3 | First test: TicketList renders | `web/tests/e2e/ticket_list.spec.ts` | 1 |
| 4 | Page Object Model | `web/tests/e2e/pages/TicketDetailPage.ts` | 2 |
| 5 | Seeding `web/public/data.json` | `web/tests/e2e/fixtures/seed.ts` | 2 |
| 6 | Priority filter flow | `web/tests/e2e/priority_filter.spec.ts` | 2 |
| 7 | Visual regression | `web/tests/e2e/visual.spec.ts` | 3 |
| 8 | E2E in CI against the container | `.github/workflows/e2e.yml` | 3 |
| 9 | Sharding & parallelism | `web/playwright.config.ts` (extend) | 3 |
| 10 | Diagnosing flakiness | `web/tests/e2e/flakiness_lab.spec.ts` | 3 |

---

## Lesson 7.1 — E2E in the Test Pyramid

**Concept.** E2E tests are slow, expensive, and high-signal — they fail when *any* layer fails. The pyramid says have many unit tests, fewer integration tests, and only a handful of E2E tests covering the most important user journeys.

**Target file:** `web/tests/e2e/README.md`.

**Level:** 1.

**TODO gaps you will fill:**
- The 3–5 user journeys that *must* work.
- Why each is on the list.
- What you will *not* test at this layer (and where it goes instead).

**How to run it:** N/A — docs only.

**Checkpoint question:** What is the cost of an E2E test that breaks on every refactor?

---

## Lesson 7.2 — Install `@playwright/test`

**Concept.** Playwright Test (the test runner) is different from Playwright (the library you used in Module 3). The runner gives you `expect`, fixtures, parallelism, and reports.

**Target file:** `web/playwright.config.ts`.

**Level:** 1.

**TODO gaps you will fill:**
- A `testDir` of `tests/e2e`.
- A `webServer` block that runs `npm run dev`.
- A `use.baseURL` of `http://localhost:5173`.

**How to run it:**
```bash
cd web && npx playwright test
```

**Checkpoint question:** Why does the `webServer` config exist instead of you starting Vite manually?

---

## Lesson 7.3 — First Test: TicketList Renders

**Concept.** The smallest useful E2E test: navigate to `/`, wait for the ticket list, assert it has at least one row. This catches every "the app crashed on load" regression.

**Target file:** `web/tests/e2e/ticket_list.spec.ts`.

**Level:** 1.

**TODO gaps you will fill:**
- `await page.goto('/')`.
- `await expect(page.getByRole('list', { name: /tickets/i })).toBeVisible()`.
- `expect(...).getByRole('listitem')).toHaveCountGreaterThan(0)`.

**How to run it:**
```bash
cd web && npx playwright test ticket_list
```

**Checkpoint question:** Why is `getByRole` preferred over a CSS class selector for E2E tests?

---

## Lesson 7.4 — Page Object Model

**Concept.** A Page Object encapsulates the selectors and actions for one page. Tests then talk to a *page object*, not the DOM. When a selector changes, you update one file.

**Target file:** `web/tests/e2e/pages/TicketDetailPage.ts`.

**Level:** 2.

**TODO gaps you will fill:**
- A class with `goto(incidentNumber)`, `header`, `steps`, `priorityBadge` getters.
- A test using only the page object.
- A note on when *not* to bother with POM.

**How to run it:**
```bash
cd web && npx playwright test ticket_detail
```

**Checkpoint question:** What's the trade-off between Page Object Model and inline selectors for a small app like this one?

---

## Lesson 7.5 — Seeding `web/public/data.json`

**Concept.** The dashboard reads its data from `web/public/data.json` (generated by `npm run generate`). For a deterministic E2E test, copy a known `data/resolution_plans/priority_3_moderate/*.json` into place before each test.

**Target file:** `web/tests/e2e/fixtures/seed.ts`.

**Level:** 2.

**TODO gaps you will fill:**
- A `seed()` helper that copies a fixture file into `web/public/data.json`.
- A `restore()` helper that puts the original back.
- A `beforeEach` / `afterEach` wiring it in.

**How to run it:** Re-run any spec.

**Checkpoint question:** Why never use the *real* `data/` folder in E2E tests?

---

## Lesson 7.6 — Priority Filter Flow

**Concept.** This test exercises a real user journey: open the dashboard, click the "Priority 1" filter, assert only P1 tickets are visible. It catches regressions in `PriorityFilter.jsx` end-to-end.

**Target file:** `web/tests/e2e/priority_filter.spec.ts`.

**Level:** 2.

**TODO gaps you will fill:**
- Seed multiple priorities of fixture tickets.
- Click the filter.
- Assert only the matching ones remain in the list.

**How to run it:**
```bash
cd web && npx playwright test priority_filter
```

**Checkpoint question:** Where could this flow break that a unit test on `PriorityFilter.jsx` alone would miss?

---

## Lesson 7.7 — Visual Regression

**Concept.** A visual regression test screenshots a known page and fails if the next run differs by more than a small threshold. It catches CSS regressions that no behavioral test would.

**Target file:** `web/tests/e2e/visual.spec.ts`.

**Level:** 3.

**TODO gaps you will fill:**
- `await expect(page).toHaveScreenshot('p3-ticket.png')`.
- A baseline run (`--update-snapshots`).
- A note on dealing with font and rendering differences across OSes.

**How to run it:**
```bash
cd web && npx playwright test visual --update-snapshots   # baseline
cd web && npx playwright test visual                      # check
```

**Checkpoint question:** Why is visual regression *more* fragile than behavioral testing, and how do you keep it useful anyway?

---

## Lesson 7.8 — E2E in CI Against the Container

**Concept.** Run the E2E suite against the *containerized* app from Module 6, not against `npm run dev`. This proves the deployed artifact works, not just your laptop.

**Target file:** `.github/workflows/e2e.yml`.

**Level:** 3.

**TODO gaps you will fill:**
- A job that runs `docker compose up -d`.
- Wait-for-port helper.
- `npx playwright test` against the running container.

**How to run it:** Push and watch the workflow.

**Checkpoint question:** What kind of bug does "test against the container" catch that "test against `npm run dev`" cannot?

---

## Lesson 7.9 — Sharding and Parallelism

**Concept.** Playwright can split your specs across N machines or workers. For AutoflowIT this is overkill today but the lesson shows you how the seam works so you're ready.

**Target file:** `web/playwright.config.ts` (extend).

**Level:** 3.

**TODO gaps you will fill:**
- A `workers: 4` config.
- A CI matrix with `shardIndex` and `shardTotal`.
- A merged HTML report.

**How to run it:**
```bash
cd web && npx playwright test --shard=1/2
```

**Checkpoint question:** What test design choices make sharding *unsafe*?

---

## Lesson 7.10 — Diagnosing Flakiness

**Concept.** Flaky tests are worse than missing tests because they teach the team to ignore failures. The cure is to make the test deterministic (fixed clocks, fixed data, explicit waits) and *never* to retry as a workaround.

**Target file:** `web/tests/e2e/flakiness_lab.spec.ts`.

**Level:** 3.

**TODO gaps you will fill:**
- A deliberately flaky test (a bad `setTimeout` or unmocked clock).
- The fix.
- A short writeup of which Playwright trace artifacts pinned the cause.

**How to run it:**
```bash
cd web && npx playwright test flakiness_lab --trace=on
```

**Checkpoint question:** Why is `playwright.config.ts > retries: 0` the right default during development?

---

### Module 7 Reflection

1. Which user journey now has end-to-end coverage that didn't before?
2. Where did you choose Page Object Model and where did you skip it?
3. What's your one rule for keeping the E2E suite from becoming flaky?

---

# Module 8 — Infrastructure & Environment Automation

**Why this module matters for AutoflowIT:** Manual `.env` handoffs and inconsistent dev setups are real today. This module gives you a `Makefile` task hub, Compose profiles for dev/demo, structured logs, and a metrics file — all from inside the existing repo, no new infrastructure.

**Prerequisites:** Module 4 (CLI), Module 6 (Docker).

**Tools installed:**

```bash
# On Windows: GNU make via chocolatey or git bash already ships it.
choco install make
```

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | Environment parity | `docs/lessons/8_1_parity.md` | 1 |
| 2 | `Makefile` task hub | `Makefile` | 2 |
| 3 | Healthcheck | `scripts/healthcheck.py` | 2 |
| 4 | Secrets hierarchy | `docs/lessons/8_4_secrets.md` | 1 |
| 5 | Compose profiles | `docker-compose.yml` (extend) | 2 |
| 6 | Terraform tour (conceptual) | `docs/lessons/8_6_terraform.md` + `infra/main.tf` | 3 |
| 7 | Config templating | `scripts/render_thresholds.py` | 3 |
| 8 | LanceDB schema versioning | `scripts/migrate_lancedb.py` | 3 |
| 9 | Structured JSONL logs | `scripts/_jsonl_logging.py` | 2 |
| 10 | Metrics file | `scripts/emit_metrics.py` | 2 |

---

## Lesson 8.1 — Environment Parity

**Concept.** Bugs that only happen in production usually come from environments diverging silently. The cheapest fix is to make dev, test, and prod identical — same Python version, same OS family, same configuration shape, same secrets *names*.

**Target file:** `docs/lessons/8_1_parity.md`.

**Level:** 1.

**TODO gaps you will fill:**
- A list of every place AutoflowIT environments could diverge today.
- A "must match" / "may differ" classification.
- A note on which Module 6 lesson already enforces parity.

**How to run it:** N/A — docs only.

**Checkpoint question:** What's the most expensive parity violation you can imagine for AutoflowIT?

---

## Lesson 8.2 — `Makefile` Task Hub

**Concept.** A `Makefile` is a discoverable list of project commands. `make test`, `make run`, `make index-kb`, `make web-dev` — everyone uses the same names.

**Target file:** `Makefile`.

**Level:** 2.

**TODO gaps you will fill:**
- `.PHONY: install test run index-kb web-dev`.
- One rule per command, each calling the underlying script or `cli.py` command.
- A `make help` target that prints the rules.

**How to run it:**
```bash
make help
make test
```

**Checkpoint question:** Why a `Makefile` instead of a top-level `package.json` scripts block?

---

## Lesson 8.3 — Healthcheck

**Concept.** A health check answers "is this thing alive?" without doing real work. For a script-based pipeline, that's a JSON file written to `data/health.json` after every successful run.

**Target file:** `scripts/healthcheck.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A function called by `cli.py all` after success.
- It writes `{"status": "ok", "ts": ..., "last_priority": ...}`.
- A reader function that returns "stale" if the file is older than N hours.

**How to run it:**
```bash
python scripts/healthcheck.py --check
```

**Checkpoint question:** Why is a stale heartbeat usually a worse signal than an explicit error?

---

## Lesson 8.4 — Secrets Hierarchy

**Concept.** Secrets live in three places and never anywhere else: a local `.env` (gitignored), GitHub Actions secrets (CI), and a vault for production (conceptual today). The hierarchy's job is to make sure the *names* match across all three.

**Target file:** `docs/lessons/8_4_secrets.md`.

**Level:** 1.

**TODO gaps you will fill:**
- A table mapping `.env.example` keys → CI secret names → vault path.
- A note on rotation.
- A negative example: secrets in the Dockerfile.

**How to run it:** N/A — docs only.

**Checkpoint question:** Why must the *names* be identical across environments even if the *values* are not?

---

## Lesson 8.5 — Compose Profiles for `dev` vs `demo`

**Concept.** Compose profiles let you run subsets of services. AutoflowIT has a "dev" mode (real ServiceNow creds expected) and a "demo" mode (uses fixtures from `data/`). One file, two profiles.

**Target file:** `docker-compose.yml` (extend from Module 6).

**Level:** 2.

**TODO gaps you will fill:**
- A `profiles: ["dev"]` on the pipeline service.
- A `profiles: ["demo"]` on a "fixture-loader" sidecar.
- A documented `docker compose --profile demo up`.

**How to run it:**
```bash
docker compose --profile demo up
```

**Checkpoint question:** When would you split into two compose files instead of using profiles?

---

## Lesson 8.6 — Terraform Tour (Conceptual)

**Concept.** Terraform is declarative infrastructure as code. You describe the *desired* state; Terraform figures out the API calls. AutoflowIT doesn't need cloud infra today, but the tour gives you the mental model: providers, resources, state, plan, apply.

**Target file:** `infra/main.tf` (an HCL skeleton — no real `terraform apply`).

**Level:** 3.

**TODO gaps you will fill:**
- A provider block (any).
- A single `resource "aws_s3_bucket"` for "future KB artifacts".
- A `terraform plan` command in the lesson notes — no `apply`.

**How to run it:**
```bash
terraform -chdir=infra init
terraform -chdir=infra plan
```

**Checkpoint question:** Why is "state" the part of Terraform that gets people in trouble most often?

---

## Lesson 8.7 — Config Templating

**Concept.** Today [config/thresholds.yaml](config/thresholds.yaml) is a single file. In a multi-environment world, you'd template it per environment. This lesson writes the renderer.

**Target file:** `scripts/render_thresholds.py`.

**Level:** 3.

**TODO gaps you will fill:**
- Read a `thresholds.template.yaml` with `${...}` placeholders.
- Substitute from env vars or a per-env JSON.
- Write the rendered file to `config/thresholds.<env>.yaml`.

**How to run it:**
```bash
python scripts/render_thresholds.py --env dev
```

**Checkpoint question:** Why is templating safer than maintaining N hand-edited YAMLs?

---

## Lesson 8.8 — LanceDB Schema Versioning

**Concept.** When you change the embedding model or add a column, the existing `data/lancedb_kb` table is now stale. A migration script bumps the schema version and rebuilds.

**Target file:** `scripts/migrate_lancedb.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A `SCHEMA_VERSION` constant in the script.
- A check on startup: if the on-disk version differs, rebuild.
- A `--dry-run` mode.

**How to run it:**
```bash
python scripts/migrate_lancedb.py --check
python scripts/migrate_lancedb.py --apply
```

**Checkpoint question:** Why store the schema version in the table itself (a metadata row) rather than only in the script?

---

## Lesson 8.9 — Structured JSONL Logs

**Concept.** A line of JSON per log event makes logs grep-able, sortable, and ingestable by anything. This is the upgrade path beyond Lesson 4.6's `_logging.py`.

**Target file:** `scripts/_jsonl_logging.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `JsonlFormatter` extending `logging.Formatter`.
- A `get_jsonl_logger(name, path)` helper.
- A test that tails the file and parses each line.

**How to run it:**
```bash
python -c "from scripts._jsonl_logging import get_jsonl_logger; get_jsonl_logger('demo','logs/demo.jsonl').info('hi', extra={'priority':3})"
```

**Checkpoint question:** What problem do JSONL logs solve that pretty-printed logs do not?

---

## Lesson 8.10 — Metrics File

**Concept.** A metrics file is the "what happened, summarized" complement to the logs' "what happened, in detail". Even a single CSV updated per run is enough to spot trends.

**Target file:** `scripts/emit_metrics.py`.

**Level:** 2.

**TODO gaps you will fill:**
- Walk `data/resolution_plans/`.
- Group by category and decision.
- Append a row to `data/metrics/decisions.csv` per run.

**How to run it:**
```bash
python scripts/emit_metrics.py
```

**Checkpoint question:** Why prefer "append a row per run" over "overwrite a snapshot"?

---

### Module 8 Reflection

1. Where in the existing repo did parity actually slip, and how did you close the gap?
2. What did the metrics file reveal that you couldn't see before?
3. If you had to bring on a second engineer tomorrow, which lesson's output would matter most for their first day?

---

# Module 9 — Advanced Testing Patterns

**Why this module matters for AutoflowIT:** Once Modules 1, 2, and 5 exist, this module *hardens* the highest-risk component: the confidence scorer in [scripts/run_confidence_scoring.py](scripts/run_confidence_scoring.py). Property tests, mutation tests, and snapshot tests all attack different failure modes.

**Prerequisites:** Modules 1, 2, 5.

**Tools installed:**

```bash
python -m pip install hypothesis==6.* mutmut==2.* pytest-snapshot==0.9.* bandit==1.* pip-audit==2.* locust==2.*
```

**Lessons:**

| # | Title | Target file | Level |
|---|---|---|---|
| 1 | Mocks vs fakes vs stubs vs spies | `tests/unit/test_doubles_taxonomy.py` | 2 |
| 2 | Time-dependent code with `freezegun` | `tests/unit/test_change_freeze_window.py` | 2 |
| 3 | Property tests with Hypothesis | `tests/property/test_score_bounds.py` | 3 |
| 4 | Snapshot test for resolution plan JSON | `tests/snapshot/test_plan_shape.py` | 2 |
| 5 | Mutation testing | `mutmut.ini` + run notes | 3 |
| 6 | Test doubles for retry/backoff | `tests/unit/test_servicenow_flake.py` | 3 |
| 7 | Load test with Locust | `tests/load/locustfile.py` | 3 |
| 8 | `bandit` + `pip-audit` in CI | `.github/workflows/security.yml` | 2 |
| 9 | Golden transcripts for the LLM step | `tests/integration/test_openrouter_golden.py` | 3 |
| 10 | Tagging tests for selective runs | `pytest.ini` (extend) | 2 |

---

## Lesson 9.1 — Mocks vs Fakes vs Stubs vs Spies

**Concept.** "Mock" is overloaded. A *stub* returns a canned answer; a *fake* is a working in-memory replacement; a *mock* asserts on how it was called; a *spy* records calls without changing behavior. Picking the right one is half the battle.

**Target file:** `tests/unit/test_doubles_taxonomy.py`.

**Level:** 2.

**TODO gaps you will fill:**
- One example of each kind, all targeting `openrouter_api_call`.
- A short comment on which is the right tool for which situation in AutoflowIT.

**How to run it:**
```bash
python -m pytest tests/unit/test_doubles_taxonomy.py -v
```

**Checkpoint question:** When does asserting on call-arguments (mock) lock you into the implementation in a bad way?

---

## Lesson 9.2 — Time-Dependent Code with `freezegun`

**Concept.** Anything that calls `datetime.now()` becomes flaky over time. `freezegun` lets you pin "now" to a fixed instant. Use it for change-freeze-window logic.

**Target file:** `tests/unit/test_change_freeze_window.py`.

**Level:** 2.

**TODO gaps you will fill:**
- A `@freeze_time("2026-04-12 14:00:00")` decorator.
- An assertion that "we are inside the freeze window" returns True.
- A second test outside the window.

**How to run it:**
```bash
python -m pytest tests/unit/test_change_freeze_window.py -v
```

**Checkpoint question:** Why is freezing time better than mocking the function under test?

---

## Lesson 9.3 — Property Tests on the Confidence Scorer

**Concept.** A property test generates inputs and asserts an *invariant* (e.g. "score ∈ [0, 1] for any input"). Hypothesis automatically shrinks failures to a minimal counterexample. Targeting `_score()` in [scripts/run_confidence_scoring.py](scripts/run_confidence_scoring.py).

**Target file:** `tests/property/test_score_bounds.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A `@given(...)` strategy producing realistic candidate dicts.
- An assertion on the bounds.
- A second invariant: "increasing source quality never decreases the score".

**How to run it:**
```bash
python -m pytest tests/property -v
```

**Checkpoint question:** Why are property tests especially valuable for the *scorer* compared to the rest of the pipeline?

---

## Lesson 9.4 — Snapshot Test for the Resolution Plan Shape

**Concept.** A snapshot test serializes the output once and asserts equality on every later run. Cheap regression coverage for complex JSON structures like resolution plans.

**Target file:** `tests/snapshot/test_plan_shape.py`.

**Level:** 2.

**TODO gaps you will fill:**
- Run the planner against a fixture incident.
- Snapshot the resulting plan with `pytest-snapshot`.
- A note on when and how to update the snapshot deliberately.

**How to run it:**
```bash
python -m pytest tests/snapshot -v
python -m pytest tests/snapshot --snapshot-update     # only when intentional
```

**Checkpoint question:** What is the social risk of "just update the snapshot" being too easy in code review?

---

## Lesson 9.5 — Mutation Testing

**Concept.** Mutation testing tweaks your code (e.g. flips `>` to `>=`) and re-runs the tests. If they still pass, your tests aren't sensitive enough. The metric is the mutation score.

**Target file:** `mutmut.ini` plus a lesson README.

**Level:** 3.

**TODO gaps you will fill:**
- An `mutmut.ini` scoping mutation to `scripts/run_confidence_scoring.py`.
- A documented `mutmut run` and `mutmut results` flow.
- A short note on which surviving mutants to fix first.

**How to run it:**
```bash
mutmut run
mutmut results
```

**Checkpoint question:** Why is "100% mutation score" usually not the right goal?

---

## Lesson 9.6 — Test Doubles for ServiceNow Flakiness

**Concept.** A real ServiceNow instance returns 500s sometimes. The retry decorator from Module 4 Lesson 8 needs tests that *force* it to retry. A controllable fake ServiceNow client is the right tool.

**Target file:** `tests/unit/test_servicenow_flake.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A `FlakyServiceNow` fake that fails the first 2 calls and succeeds on the third.
- A test asserting the retry decorator hits exactly 3 calls and returns success.
- A test asserting that 4 failures result in the exception propagating.

**How to run it:**
```bash
python -m pytest tests/unit/test_servicenow_flake.py -v
```

**Checkpoint question:** Why is "fail twice then succeed" a more useful flake than "always fail"?

---

## Lesson 9.7 — Load Test with Locust

**Concept.** Locust spins up many simulated users hitting your code. AutoflowIT's main hot path is `search_knowledge_base`; the lesson hammers it to find the throughput ceiling.

**Target file:** `tests/load/locustfile.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A `User` class with a `task` calling `search_knowledge_base`.
- Realistic query phrases.
- A short README on interpreting the report.

**How to run it:**
```bash
locust -f tests/load/locustfile.py --headless -u 20 -r 5 -t 1m
```

**Checkpoint question:** Why is load testing the *embedding* call cheaper to do once per release than nightly?

---

## Lesson 9.8 — `bandit` and `pip-audit` in CI

**Concept.** `bandit` is SAST (it reads your code looking for risky patterns); `pip-audit` reads `requirements.txt` and reports CVEs. Both run in seconds and belong in CI.

**Target file:** `.github/workflows/security.yml`.

**Level:** 2.

**TODO gaps you will fill:**
- A new job running both tools.
- A `--severity-level=high` gate on bandit.
- A scheduled (cron) trigger so dependency CVEs are caught even with no commits.

**How to run it:**
```bash
bandit -r scripts
pip-audit -r requirements.txt
```

**Checkpoint question:** Why run `pip-audit` on a schedule, not just on PR?

---

## Lesson 9.9 — Golden Transcripts for the LLM Step

**Concept.** [scripts/openrouter_api_call.py](scripts/openrouter_api_call.py) calls an LLM whose output varies. A "golden transcript" pins one good response and asserts the *parsing* code keeps handling it. You re-record only when you deliberately change the prompt.

**Target file:** `tests/integration/test_openrouter_golden.py`.

**Level:** 3.

**TODO gaps you will fill:**
- A saved JSON response under `tests/integration/golden/openrouter_p3_disk.json`.
- A test that loads it, runs the parsing code, and asserts on the structured output.
- A documented re-record command for when the prompt changes.

**How to run it:**
```bash
python -m pytest tests/integration/test_openrouter_golden.py -v
```

**Checkpoint question:** What's the difference between a golden transcript and a contract test, and when do you need both?

---

## Lesson 9.10 — Tagging Tests for Selective Runs

**Concept.** As the suite grows, you want to run "only fast tests" on every save and "everything" on CI. Markers (`@pytest.mark.slow`, `@pytest.mark.needs_net`, `@pytest.mark.critical`) make that selection trivial.

**Target file:** `pytest.ini` (extend from Module 1 Lesson 2).

**Level:** 2.

**TODO gaps you will fill:**
- Register `slow`, `needs_net`, `critical` markers.
- Apply them to existing tests where appropriate.
- A documented `pytest -m "not slow"` and `pytest -m critical` pair of commands.

**How to run it:**
```bash
python -m pytest -m "not slow"
python -m pytest -m critical
```

**Checkpoint question:** Which marker has the highest signal in a green/red dashboard, and why?

---

### Module 9 Reflection

1. Which surviving mutant did you find the least comfortable about, and how did you fix it?
2. Where did Hypothesis find a bug you wouldn't have written a test for?
3. What's the one test you'd run as a "I'm scared to ship this" smoke check?

---

## What to Do Next

Ready to start? Pick your path:

- **Start at Lesson 1.1** (the canonical beginning):
  > `start Module 1, Lesson 1`

- **Skip to a specific lesson:**
  > `start Module 5, Lesson 3`

- **Take a guided path:**
  > `walk me through the "Stop breaking the pipeline on refactors" path`

When you do, Claude will re-inspect the relevant files in this repo, generate the lesson's boilerplate file with `# TODO` markers, and wait for you to fill in the gaps. Then you'll run it together, review the result, and answer the checkpoint question.

Welcome to the course.
