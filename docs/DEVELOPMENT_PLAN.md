# Incremental development plan

Build one reviewable step at a time. This plan proposes a sequence. Start each step only when requested. The [progress log](PROGRESS.md) records actual work. Numbers refer to the required `docs/learning/STEP_XX.md` notes. Feature IDs refer to the [MVP acceptance criteria](PROJECT_SPEC.md#mvp-acceptance-criteria).

Before every step, inspect the current implementation and identify the smallest change that meets the requested outcome. Follow [AGENTS.md](../AGENTS.md) for tests, reporting and learning notes. Use synthetic data, deterministic fake providers and disposable databases by default. Introduce each dependency only when needed.

## Design baseline

Steps 01 and 02 cover documentation only. Step 03 establishes the monorepo and tools. Application development begins with the health endpoint in Step 04. The remaining proposed steps follow in their original order through Step 23.

| Step | Documentation | Record |
| --- | --- | --- |
| 01 | Repository instructions, product scope and initial plan | [Documentation baseline](PROGRESS.md#documentation-baseline). No implementation or retrospective learning note. |
| 02 | System boundaries, flows, API, data model, job processing, trade-offs and threats | [Architecture](ARCHITECTURE.md) and [Step 02 learning note](learning/STEP_02.md) |

## Phase 1 — Establish the service boundary

| Step | Deliverable | Verification before moving on |
| --- | --- | --- |
| 03 | [Monorepo setup](learning/STEP_03.md), runtime versions, dependency locks, environment examples and development commands. | Verify locked installs, Git exclusions, lint, formatting and repository tests. |
| 04 | Minimal FastAPI application with [the health endpoint](API_CONTRACTS.md#entry-points) and a focused test. Defer databases, secrets, UI and AI. | Run the test and verify a local request returns HTTP 200 and the documented JSON body without external services. |
| 05 | SQLAlchemy session management, initial Alembic migration and disposable PostgreSQL with Docker Compose. | Apply migrations to a clean database, check rollback where supported and verify failed transactions leave no partial data. |
| 06 | Supabase Auth with GitHub OAuth, owner-scoped projects and revocable ingestion keys (F01, F03). | Test invalid or expired tokens, a second owner's access attempt, key rotation and the inability of SDK keys to read data. |

**Exit condition** — an authenticated developer can create an isolated project and issue a narrowly scoped ingestion credential.

## Phase 2 — Deliver monitoring without AI

| Step | Deliverable | Verification before moving on |
| --- | --- | --- |
| 07 | Event ingestion with redaction, validation, deduplication and [rate limits](DATA_AND_JOBS.md#rate-and-storage-budgets) (F01). | Submit valid logs and exceptions, duplicate IDs, malformed requests and oversized bodies. Inspect stored records for sensitive fields. |
| 08 | Installable Python SDK for logging and exception capture (F01). | Use a local test app and fake transport. Verify traceback capture, redaction, bounded retries and unchanged host behavior on timeout. |
| 09 | Incident grouping, priority and read endpoints with occurrence history and related logs (F02). | Check the five-event example, time-window boundaries, concurrent duplicate events and separation across projects, functions and environments. |
| 10 | Next.js sign-in, project setup, incident list and detail pages (F01–F03). | Run type, lint and UI checks. Trace an SDK event to the signed-in dashboard and check empty, loading, error and denied states. |

**Exit condition** — the developer can investigate a recurring failure by hand even with model and GitHub repository access disabled.

## Phase 3 — Retrieve authorized evidence

| Step | Deliverable | Verification before moving on |
| --- | --- | --- |
| 11 | [GitHub App connection](INVESTIGATION.md#connect-a-repository), selection, grant checks and disconnect control (F03). | Use a fake GitHub API to reject forged callbacks, unselected repositories and revoked access. Confirm that connection performs no repository writes. |
| 12 | [PostgreSQL job runner](DATA_AND_JOBS.md#postgresql-backed-processing) for indexing and purge, pinned Python indexing with Sentence Transformers, pgvector and scoped retrieval (F04). | Migrate an isolated database. Check expected paths and line ranges, repeated indexing, lease expiry, restart, purge, excluded files and zero cross-project or cross-revision results. |
| 13 | Groq adapter for GPT-OSS 120B, typed response schemas, tool allowlist, budgets and per-call metrics (F05, F12). | Simulate valid and malformed responses, rate limits, forbidden tool requests, timeouts and missing token counts. Seed a small labeled evaluation set. |

**Exit condition** — a traceback can retrieve relevant, authorized source with precise citations. No generated output can trigger a write.

## Phase 4 — Build one workflow in increments

Add each node to the same graph. End the graph at the latest implemented node until the next step is requested. No intermediate version may publish changes.

| Step | Deliverable | Verification before moving on |
| --- | --- | --- |
| 14 | Triage Agent, typed run state, checkpoints and a user-initiated investigation job (F02, F05). | Verify a repeatable summary, recorded urgency rationale, bounded model calls and recoverable provider failure. |
| 15 | Investigation Agent, read-only retrieval tools and an evidence view (F05, F06). | Compare diagnoses with labeled cases. Reject invented references. Test insufficient evidence, conflicting releases and instructions embedded in logs. |
| 16 | Fix Agent, versioned proposals and a complete diff view (F07). | Verify the patch targets the pinned base and cites its rationale. Confirm missing evidence prevents a proposal and no GitHub write occurs. |
| 17 | Validation Agent with mandatory deterministic static checks and an explanatory report (F08). | Test malformed diffs, forbidden paths, syntax errors and check timeouts using inert text. Verify model output cannot override failures and no repository code runs. |
| 18 | Durable human approval node, authenticated review UI and decision audit (F09). | Pause, restart and resume the same run. Reject forged decisions, stale diffs and duplicate approvals. Confirm rejection is terminal and no write client is available yet. |
| 19 | GitHub PR execution node with an approval-bound job, dedicated branch, idempotent recovery and PR link (F10). | Mock denial, permission loss, base movement, branch conflict, concurrent submission and a timeout after PR creation. Verify one approved PR, zero denied writes and no merge. |

**Exit condition** — all six nodes work together. A real PR demonstration requires a designated repository and explicit approval of that specific patch.

## Phase 5 — Complete the developer experience

| Step | Deliverable | Verification before moving on |
| --- | --- | --- |
| 20 | Read-only incident chat with queued replies, evidence links and bounded history (F11). | Verify grounded follow-ups, missing-context responses, project isolation and refusal of approval or publication through chat. |
| 21 | Repeatable evaluation runner, per-run usage and Recharts dashboard (F12). | Compare labeled cases across prompt versions. Reconcile retry totals, missing usage, failure counts and latency separately from human review time. |
| 22 | Complete local Docker Compose setup, GitHub Actions checks, setup guide and synthetic demo (F01–F12). | Follow the guide from a clean checkout. Run trusted tests and the [end-to-end demonstration](PROJECT_SPEC.md#end-to-end-demonstration) with simulated providers by default. Record any live paths left unverified. |
| 23 | Optional hosted demo readiness for Vercel, Render and Supabase. | Check memory, startup time, quotas, secrets, data retention, callback URLs and rollback instructions. Document any free-tier limits and retain a local fallback. |

**Exit condition** — the portfolio demo is reproducible, explains the evidence and limitations, and reports measured results. Hosting is a separate manual decision. The plan includes no automatic production deployment.

## Definition of done for each step

- The requested behavior and relevant failure cases have tests. Run the applicable checks and record real results, including failures or blockers.
- Review the change against [security requirements](SECURITY.md), especially data isolation, code execution and external effects.
- Update [progress](PROGRESS.md) and create the numbered learning note with all nine sections in [AGENTS.md](../AGENTS.md#required-implementation-records). Correct any affected setup instructions.
- If an acceptance check remains unresolved, mark the step partial or blocked. Stop before the next step.
