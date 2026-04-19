# AutoflowIT Automation Course — Speedrun (Brief)

> 17 selected lessons, ~4 hours of focused work, completes the spine of [AUTOMATION_COURSE.md](AUTOMATION_COURSE.md).
> Module 3 (Browser/UI) skipped entirely — ServiceNow REST + KB ingestion already covers it.
> The brief is a pick-list, not a textbook: each lesson links back to the full deep-dive in the original course file.

## How to use this

1. Walk the lessons top-to-bottom. Each one names its target file and original lesson location.
2. For the actual TODO content, open the linked section of [AUTOMATION_COURSE.md](AUTOMATION_COURSE.md) and follow it.
3. Need the deep-dive boilerplate? In chat say `start Module N, Lesson M` and the `automation-teacher` skill regenerates it.
4. Skip nothing in this brief — every lesson here is load-bearing for what comes after it.

## Repo-wide constraints (apply to every lesson)

1. Never hardcode incident numbers — discover from `data/extractions/priority_*`.
2. Functional style by default; no new classes unless the file already uses them.
3. `print()` with `━` dividers until **Lesson 4.6** introduces `logging`.
4. Preserve `priority_N_label` folder layout in all I/O.
5. UTF-8 reconfigure at the top of every new script.
6. ServiceNow work notes only — never customer-visible.
7. Never auto-resolve P1, P2, or Security incidents.

---

## Module 1 — Finish what's started (≈ 45 min)

Lessons 1.1–1.5 and 1.8 are already done in [tests/unit/](../tests/unit/). Skip them. The four below have boilerplate on disk but unfilled `NotImplementedError` gaps — finish them in place.

- **1.6 Isolation** *(L2, ~10 min)* — file: [tests/unit/test_isolation_demo.py](../tests/unit/test_isolation_demo.py) — fix the shared-state bug, prove order-independence. → see AUTOMATION_COURSE.md L259–281.
- **1.7 Mock `requests.get`** *(L2, ~15 min)* — file: [tests/unit/test_extract_ticket_http.py](../tests/unit/test_extract_ticket_http.py) — patch `scripts.extract_ticket.requests.get`, assert URL. → see AUTOMATION_COURSE.md L282–303.
- **1.9 Coverage** *(L3, ~10 min)* — file: [tests/unit/test_resolution_plan.py](../tests/unit/test_resolution_plan.py) — happy-path + no-candidates branch; run `pytest --cov=scripts.run_resolution_plan --cov-report=term-missing`. → see AUTOMATION_COURSE.md L325–346.
- **1.10 Edge cases** *(L3, ~15 min)* — file: [tests/unit/test_edge_cases.py](../tests/unit/test_edge_cases.py) — fill the 6 boundary tests (missing `cmdb_ci`, malformed JSON, empty priority folder, unicode, etc.). → see AUTOMATION_COURSE.md L347–368.

---

## Module 2 — Pipeline-protection trio (≈ 75 min)

Module 2 has 10 lessons; we keep the 3 that catch the #1 real risk (stage-1→stage-2 schema drift). Dropped: 2.1 (docs only), 2.4 (variant of 2.2), 2.6 (factory_boy polish), 2.7 (covered conceptually by 2.2), 2.8/2.9 (more `tmp_path` already learned in 1.8), 2.10 (process not concept).

- **2.2 HTTP mocking with `responses`** *(L2, ~25 min)* — target: `tests/integration/test_servicenow_client.py`. `pip install responses==0.25.*`. Sharper than `unittest.mock` because it asserts URL+method. → see AUTOMATION_COURSE.md L425–446.
- **2.3 Stage-1 integration test** *(L2, ~25 min)* — target: `tests/integration/test_extract_ticket_pipeline.py`. Combines 2.2 + `tmp_path`; runs `extract_ticket.py` end-to-end against fake ServiceNow, asserts the JSON lands in the right `priority_*` folder. → see AUTOMATION_COURSE.md L447–468.
- **2.5 Contract test for extraction JSON** *(L2, ~25 min)* — target: `tests/integration/test_extraction_contract.py`. Pins the *shape* of data crossing each seam; if a future refactor renames `ci_profile`, this fails immediately. → see AUTOMATION_COURSE.md L492–513.

---

## Module 3 — SKIPPED

All 10 lessons dropped. Reason: ServiceNow REST API + KB ingestion already cover the data we need. Browser automation is not on the critical path. If you ever need to scrape a ServiceNow form field that REST doesn't expose, come back to lessons 3.1 + 3.5 specifically.

---

## Module 4 — Two repo-changing lessons (≈ 30 min)

Module 4 has 10 lessons; we keep the 2 that change patterns repo-wide. Dropped: 4.1 shell orch, 4.2 archive, 4.3 CSV export, 4.4 APScheduler, 4.5 secrets (covered by CI), 4.7 idempotency, 4.8 backoff, 4.9 rate limit.

- **4.6 Introduce `logging`** *(L2, ~15 min)* — refactor one stage script from `print()` to the `logging` module. After this lesson, the repo-wide constraint #3 above flips: new code uses `logging`, not `print()`. → see AUTOMATION_COURSE.md L1033–1054.
- **4.10 CLI with `typer`** *(L2, ~15 min)* — target: `scripts/cli.py`. One CLI entry point that wraps the 5 stage scripts with subcommands. → see AUTOMATION_COURSE.md L1121–1143.

---

## Module 5 — Bare-minimum CI (≈ 30 min)

Module 5 has 10 lessons; we keep the 2 that turn the test suite into a quality gate. Dropped: 5.2 matrix, 5.3 cache, 5.5 multi-OS, 5.6 secrets, 5.7 artifacts, 5.8 branch protection, 5.9 deploy, 5.10 rollback.

- **5.1 First workflow** *(L1, ~15 min)* — target: `.github/workflows/ci.yml`. Runs pytest on every push. → see AUTOMATION_COURSE.md L1181–1198.
- **5.4 Ruff lint gate** *(L2, ~15 min)* — extend the same workflow. Cheapest, highest-signal CI check. → see AUTOMATION_COURSE.md L1235–1256.

---

## Module 6 — Container minimum (≈ 30 min)

Module 6 has 10 lessons; we keep the 2 that get the repo running anywhere. Dropped: 6.2 build/tag, 6.3 layer cache, 6.4 env vars, 6.6 volumes, 6.7 networking, 6.8 multi-stage, 6.9 push in CI, 6.10 full pipeline run.

- **6.1 First Dockerfile** *(L1, ~15 min)* — target: `Dockerfile`. Concept-dense: base image, COPY, RUN, CMD all at once. → see AUTOMATION_COURSE.md L1407–1429.
- **6.5 Compose: pipeline + web** *(L2, ~15 min)* — target: `docker-compose.yml`. Brings up the agent + web frontend with `docker compose up`. → see AUTOMATION_COURSE.md L1496–1517.

---

## Module 7 — One real E2E test (≈ 20 min)

Module 7 has 10 lessons; we keep the 1 that proves the full stack works. Dropped: 7.1 concept, 7.2 install (bundled into 7.3), 7.4 page object, 7.5 seeding, 7.6 filter flow, 7.7 visual regression, 7.8 CI, 7.9 sharding, 7.10 flakiness.

- **7.3 First test: TicketList renders** *(L2, ~20 min)* — target: `web/e2e/ticket_list.spec.ts`. `npm i -D @playwright/test && npx playwright install chromium`. One assertion validates the whole stack end-to-end. → see AUTOMATION_COURSE.md L1696–1717.

---

## Module 8 — One automation hub (≈ 15 min)

Module 8 has 10 lessons; we keep the 1 that documents and runs every project task. Dropped: 8.1 parity, 8.3 healthcheck, 8.4 secrets, 8.5 compose profiles, 8.6 Terraform, 8.7 templating, 8.8 schema versioning, 8.9 JSONL logs, 8.10 metrics.

- **8.2 `Makefile` task hub** *(L2, ~15 min)* — target: `Makefile`. Targets: `make test`, `make lint`, `make build`, `make run`. Becomes the entry point new contributors read. → see AUTOMATION_COURSE.md L1924–1946.

---

## Module 9 — Two advanced patterns worth knowing (≈ 30 min)

Module 9 has 10 lessons; we keep the 2 that have the highest ROI per minute. Dropped: 9.1 doubles taxonomy, 9.3 hypothesis, 9.5 mutation testing, 9.6 servicenow doubles, 9.7 locust, 9.8 bandit, 9.9 golden transcripts, 9.10 tagging.

- **9.2 Time-dependent code with `freezegun`** *(L2, ~15 min)* — `pip install freezegun==1.5.*`. Freeze `datetime.now()` so confidence-scoring tests are deterministic. → see AUTOMATION_COURSE.md L2180–2201.
- **9.4 Snapshot test for resolution plan** *(L2, ~15 min)* — target: `tests/unit/test_resolution_plan_snapshot.py`. Locks the full resolution-plan output structure without writing 50 individual assertions. → see AUTOMATION_COURSE.md L2224–2246.

---

## Total: 17 lessons ≈ 3 h 55 min

| Module | Lessons | Time |
|---|---|---|
| 1 (finish partials) | 1.6, 1.7, 1.9, 1.10 | ~45 min |
| 2 (integration) | 2.2, 2.3, 2.5 | ~75 min |
| 3 | — | skipped |
| 4 (task automation) | 4.6, 4.10 | ~30 min |
| 5 (CI) | 5.1, 5.4 | ~30 min |
| 6 (Docker) | 6.1, 6.5 | ~30 min |
| 7 (E2E) | 7.3 | ~20 min |
| 8 (Makefile) | 8.2 | ~15 min |
| 9 (advanced testing) | 9.2, 9.4 | ~30 min |

## When you finish

Type `start Module N, Lesson M` only if you want the original deep-dive boilerplate from a lesson the speedrun skipped — the file paths above are enough for the lessons in this brief.
