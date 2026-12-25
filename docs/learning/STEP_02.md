# Step 02 · Designing opsPilot AI

**2026-12-25 · Architecture only.** Follow the [architecture guide](../ARCHITECTURE.md) alongside this walkthrough. No application code, schemas, provider accounts or deployments were created.

## Concepts used

- **Modular monolith.** One backend owns the rules. The monitoring module can group an exception without waiting for the repository, model or UI.
- **Tenant isolation.** A project scopes every record. Even the same owner's second project must never contribute evidence to the first.
- **Idempotency.** Replaying one SDK event must preserve the original failure count. A PR retry requires checking remote state because GitHub and PostgreSQL cannot commit together.
- **Leases and checkpoints.** A lease temporarily gives one runner the right to save a job result. A checkpoint records where the graph can continue. A human can take hours to review a patch without holding a lease.
- **Retrieval-augmented generation.** Traceback matches and vector search supply cited evidence from one commit. The model must distinguish observations from explanations.
- **Conditional approval.** The browser returns a review ETag with the human decision. The server checks that the reviewed target, diff and report still match.

## Changed files

| File | Purpose |
| --- | --- |
| [ARCHITECTURE.md](../ARCHITECTURE.md) | System, frontend, backend, session and ingestion boundaries, deployment choices and scale signals |
| [INVESTIGATION.md](../INVESTIGATION.md) | GitHub App, RAG, four AI nodes, human review and PR execution |
| [DATA_AND_JOBS.md](../DATA_AND_JOBS.md) | Relational design, tenant keys, job recovery and budgets |
| [API_CONTRACTS.md](../API_CONTRACTS.md) | Proposed HTTP requests, results and errors |
| [SECURITY.md](../SECURITY.md) | Threats, safeguards, isolation and negative test scenarios |
| [DEVELOPMENT_PLAN.md](../DEVELOPMENT_PLAN.md) | Reserve Steps 01 and 02 for planning and move the unstarted implementation sequence to 03–22 |
| [PROGRESS.md](../PROGRESS.md) | Record the scope, verification and pending work |
| [STEP_02.md](STEP_02.md) | This walkthrough |

## Important functions and classes

No functions or classes exist yet. The useful entry points at this stage are contracts. `POST /v1/events` belongs to monitoring. The investigation service owns one graph with Triage, Investigation, Fix and Validation agents. The review service owns the decision transaction. Only the GitHub execution node may request a write. The future SQLAlchemy records and their relationships are shown in the [entity diagrams](../DATA_AND_JOBS.md).

## Data flow

1. The SDK submits five checkout failures, a retry and an informational log. The server stores six unique events and counts five failures in one incident.
2. The owner chooses the incident and starts an investigation. FastAPI pins the selected ready snapshot and queues a PostgreSQL job in the same transaction.
3. The runner retrieves a caller and failing line, checks the evidence, proposes a patch and performs static validation. An incomplete check blocks the review.
4. The graph pauses. The owner reviews the exact change. Rejection closes the run. Approval schedules publication after authorization and snapshot checks.
5. If the GitHub response is lost, the runner looks up the expected branch and PR before attempting any more writes. An ambiguous result stops automation.

## Architecture decisions

FastAPI is the single place for ownership, priority and publication rules. Next.js handles presentation and session plumbing. A single PostgreSQL runner avoids operating a separate queue. Exact scoped vector search is practical to try on the small demonstration dataset. The [decision table](../ARCHITECTURE.md#decisions-and-when-to-scale) explains when to revisit these choices.

## Commands to run

Run these from the repository root in PowerShell with Git installed. The local Git option avoids a global ignore file that was unreadable in the review environment. It does not change repository settings.

```powershell
git -c core.excludesFile=.git/info/exclude status --short --untracked-files=all
git diff --check
Get-ChildItem -LiteralPath docs -Recurse -Filter '*.md' | Select-String -Pattern '^```mermaid$' | Measure-Object
Get-Content -LiteralPath docs/API_CONTRACTS.md -Encoding UTF8 | Select-String -Pattern '^\| `(GET|POST|PUT|DELETE) ' | Measure-Object
```

These commands ran during the review. Git reported documentation changes and line-ending conversion warnings. The whitespace check succeeded. The two counts were 11 Mermaid blocks and 28 method/path pairs. Counting blocks alone does not check syntax. The separate parser checks are recorded in [progress](../PROGRESS.md). No application start or test command exists yet.

## Manual verification steps

These were design walkthroughs. They do not demonstrate runtime behavior.

| Walkthrough | Expected observation | Review status |
| --- | --- | --- |
| Trace one duplicate event from the SDK through the database key | Retry returns the original ID without incrementing the incident | Checked against the diagrams and contracts |
| Substitute a second project's snapshot | Owner and project checks precede retrieval, with composite keys backing them | Checked against the data and security guides |
| Remove the supporting code or fail a static check | The graph stops before human approval | Checked against the graph |
| Change the base after review | The old decision cannot authorize a write to a new target | Checked against the review and publication rules |
| Lose the response after opening a PR | The confirmed PR is reused or the result enters reconciliation | Checked against the recovery path |
| Render all diagrams locally with Mermaid | Diagrams display without syntax errors and branches can be followed | Reviewed all 11 in a temporary browser preview, simplified crowded paths and rendered again. |

## Known limitations

The project has no live routes or migrations. Static validation cannot prove a runtime fix. The in-process runner pauses when the web host sleeps. Model memory, throughput, provider permissions and rate budgets need measurement on the actual demo setup.

## Suggested learning exercises

1. Draw a timeline where a lease expires just before a worker saves its result. Identify which database condition should reject the update.
2. Explain why GitHub OAuth sign-in alone cannot authorize reading a private repository.
3. Compare an SDK retry after a lost acknowledgement with a PR retry after a lost response. Identify which facts are local and which require a GitHub read.
4. Move the five checkout failures across the five-minute window. Predict the total occurrence count and current priority at each point.
