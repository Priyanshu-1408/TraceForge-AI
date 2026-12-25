# opsPilot AI progress

**Last updated 2026-12-25** · Step 02 architecture design · **0 implementation steps completed**

The workspace contains planning documents, repository instructions and ignore rules. There is no application code, test suite, database schema, provider connection, CI workflow or deployment.

## Documentation baseline

| Area | Record |
| --- | --- |
| Product | [README](../README.md) and [project specification](PROJECT_SPEC.md) define the Python MVP, 12 feature checks and a synthetic demonstration. |
| Design | [Architecture](ARCHITECTURE.md) and [security](SECURITY.md) describe one workflow, scoped retrieval, static validation and explicit approval before writes. |
| Delivery | [Development plan](DEVELOPMENT_PLAN.md) and [repository instructions](../AGENTS.md) specify the step order, tests, progress updates and learning notes. |
| Workspace | [Ignore rules](../.gitignore) cover local secrets and generated artifacts. The baseline reserved `docs/learning/` for future walkthroughs. |

### Baseline verification

- Parsed all seven Markdown files and resolved all 33 internal links, including section anchors. Reviewed the 12 MVP capabilities, six workflow nodes, 20 proposed steps and nine required learning-note sections.
- Checked `.gitignore` in a temporary repository with `git check-ignore --no-index --stdin -z`. All 24 private or generated paths were ignored and all 18 source, example and configuration paths remained trackable.
- Application tests were not run. No implementation or test runner exists yet.

## Step 02 · System architecture

**2026-12-25 · Design complete.** [Learning note](learning/STEP_02.md)

- [Architecture](ARCHITECTURE.md) assigns business logic to FastAPI, UI and session work to Next.js, and event capture to the SDK. It documents incident rules, alternative designs, hosting limits and scaling signals.
- [Investigation](INVESTIGATION.md) covers the GitHub App, pinned source, RAG, four AI nodes in one graph and two non-AI nodes for approval and PR execution.
- [Data and jobs](DATA_AND_JOBS.md) covers the relational model, project isolation, a single PostgreSQL-backed runner, leases, retries and budgets.
- [REST contracts](API_CONTRACTS.md) and the [threat model](SECURITY.md#threat-model) define request boundaries, failure behavior and negative test cases.
- The [plan](DEVELOPMENT_PLAN.md#design-baseline) reserves Step 01 for the documentation baseline and Step 02 for this design. The original 20 unstarted implementation steps retain their order as Steps 03–22.

### Step 02 verification

- Parsed all 11 Mermaid blocks with Mermaid 11.17.2. Rendered them locally in an isolated headless browser, reviewed the layouts and simplified the system and investigation diagrams.
- Reviewed the duplicate-event, cross-project, missing-evidence, stale-review and lost-PR-response paths against the written contracts.
- Parsed 11 Markdown files and resolved 82 internal links and section anchors. Confirmed 28 distinct HTTP method/path pairs and parsed all six JSON examples. Checked the example event IDs and UUIDs, the step sequence and all nine learning sections.
- `git diff --check` passed with Windows line-ending warnings. A separate whitespace and scope check covered the new untracked documents as well. Only the eight intended Markdown files under `docs/` changed.
- No application tests, migrations, live OAuth flows, model calls, GitHub operations or deployment tests were run. There is no application implementation yet.

**Open items.** The hosting budgets and proposed thresholds need measurement. Runtime checks for isolation, retries and approval remain work for the relevant implementation steps. No blocker remains for the architecture design.

## Next planned step

[Step 03](DEVELOPMENT_PLAN.md#phase-1--establish-the-service-boundary) proposes a minimal FastAPI health endpoint and a focused test. It has not started.

## Implementation history

No implementation entries yet. Record the date, number, status, changed behavior, checks actually run and outcomes, unresolved blockers and next action for each future step. Link the corresponding `docs/learning/STEP_XX.md` note.
