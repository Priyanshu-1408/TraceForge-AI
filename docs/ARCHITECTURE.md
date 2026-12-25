# Architecture

**Design status — proposed.** opsPilot AI will be a modular monolith in a monorepo. A single FastAPI application owns the business rules, persistence, AI workflow and GitHub operations. The dashboard and SDK are clients. PostgreSQL stores both relational records and vectors.

## System boundaries

```mermaid
flowchart LR
    App["Monitored Python app"] --> SDK["Python SDK"]
    SDK -->|Sanitized events| API["FastAPI monolith"]
    Web["Next.js dashboard"] -->|Project requests| API
    Web <-->|GitHub OAuth| Auth["Supabase Auth"]
    API -->|Verify identity| Auth
    API <-->|Records and pgvector| DB[("Supabase PostgreSQL")]
    API <-->|Authorized source and approved PRs| GH["GitHub REST API"]
    API <-->|Bounded model calls| Groq["Groq API"]
```

Proposed paths describe future ownership. No application directories exist yet.

| Path | Responsibility |
| --- | --- |
| `apps/web/` | Next.js App Router and TypeScript. Use Tailwind CSS and shadcn/ui for the dashboard, TanStack Query for interactive API data and Recharts for trends. |
| `apps/api/` | FastAPI routes, Pydantic contracts, business modules, SQLAlchemy data access, Alembic migrations and the one LangGraph workflow. |
| `packages/python-sdk/` | Independently installable client for log records and exceptions, with redaction, bounded transport and no dependency on the AI stack. |
| `docs/` | Product decisions, development history, verification and learning notes. |

Backend modules call each other through Python functions with explicit inputs. Routes authenticate, validate and delegate. Keep transactions short. Never hold a database transaction open during model calls, GitHub requests or human review.

## Data ownership

| Backend module | Records and invariants |
| --- | --- |
| Identity and projects | Map the verified Supabase subject to an owned project. Store revocable ingestion key digests. Each key permits event submission to one project. |
| Monitoring | Store sanitized events unique by project and SDK event ID. Maintain one incident per scoped fingerprint with counts, receipt times and priority. |
| Repositories | Bind a project to an authorized GitHub installation and stable repository ID. Record the selected base branch, indexed commit and indexing status. |
| Retrieval | Associate chunks with project, repository, commit, path, symbol, line range, content identity and embedding model version. Publish only complete indexes. |
| Investigations | Track the incident, pinned revision, evidence references, node results, checkpoint, proposal versions and validation reports. Scope chat messages to the project and incident. |
| Review and publication | Keep the human decision, actor, time and approved proposal identity. Allow one publication record per proposal, including branch, commit, PR URL and recovery status. |
| Evaluation | Record individual model calls, latency, tokens, failures and scored fixture outcomes. Retain references to evidence in place of raw prompts. |

Use database constraints for uniqueness and ownership relationships. SQLAlchemy manages persistence and Alembic versions the schema, including pgvector setup. Keep application data behind the API and enforce project scope in every query.

## From event to evidence

1. **Ingest.** The SDK assigns an event ID before delivery and reuses it on retries. The API authenticates the key, enforces size limits, validates the event and redacts it again. Derive project identity from the key. In one transaction, insert the event and update the incident only for a newly accepted failure.
2. **Group.** Apply the [incident rules](PROJECT_SPEC.md#incident-behavior) before any AI call. Preserve the total occurrence count separately from the recent count used for priority. Incident views remain available during GitHub or Groq outages.
3. **Select a revision.** Verify project and repository access. Resolve the selected branch to a commit SHA through the GitHub App. Pin the run to that SHA. Show whether the reported release matches, differs or is unknown. For a known mismatch, keep the diagnosis qualified and block a patch until the relevant code is verified.
4. **Index.** Fetch bounded, allowlisted Python text through GitHub REST at the pinned SHA. Split around classes and functions, falling back to small line windows. Preserve original coordinates. Generate embeddings locally with a pinned Sentence Transformers model and store them with pgvector. Exclude incomplete indexes and incompatible embedding versions.
5. **Retrieve.** The custom RAG pipeline starts with exact traceback path and symbol matches. Embed a short query derived from the error and rank similar chunks with pgvector within the authorized project, repository and commit. Deduplicate overlapping matches and fit the highest-value excerpts and related events into a context budget. Return source and event references with each result.

For small projects, start with on-demand indexing and explicit refresh. Process bounded batches in the API and persist progress so another request can resume after interruption. On an index miss, show the reason and allow a refresh. Never widen the search to another project or revision.

## One LangGraph workflow

The first four nodes use AI. The final two implement application policy and external effects. All six belong to the same graph and backend process.

| Node | Input and responsibility | Result and exit conditions |
| --- | --- | --- |
| 1. Triage Agent | Read incident counts, priority and representative events. Identify the failure pattern and relevant frames. | Structured summary, urgency rationale and retrieval hints. Request more context when the event cannot be interpreted. |
| 2. Investigation Agent | Use scoped, read-only tools to fetch related logs and code. Compare explanations against cited evidence. | Observations, likely cause, uncertainty and citations. Insufficient evidence ends the run without a patch. |
| 3. Fix Agent | Read the supported diagnosis and pinned source. Propose a minimal diff with rationale, risks and suggested tests. | Immutable proposal or an explanation of why a safe change cannot be suggested. |
| 4. Validation Agent | Run deterministic static checks in application code. Use AI to assess the fit between evidence and change and explain remaining risks. | Per-check results and review summary. Missing checks, failures or unresolved blockers stop the run. A model cannot override a failed check. |
| 5. Human approval | Persist the review snapshot and pause for an authenticated decision on the displayed proposal. | Reject and stop, or record approval and resume the same run. A revised proposal requires new validation and review. |
| 6. GitHub PR execution | Reauthorize, verify the approved snapshot and reconcile any earlier attempt. Only this node can request GitHub writes. | Create a dedicated branch, commit and PR, or report why publication stopped. Persist the URL. Never merge or deploy. |

Use the OpenAI-compatible Python SDK with Groq's `openai/gpt-oss-120b`. Separate read-only tool calls from the final [structured output request](https://console.groq.com/docs/structured-outputs). Validate arguments and outputs with Pydantic, including that citations resolve to retrieved evidence. Cap tool calls, prompt size, timeouts and repair attempts. Return an explicit failure when a result remains invalid.

Keep graph state small with project, incident, run and proposal IDs, the base SHA, evidence references and typed node results. Use a PostgreSQL-backed checkpoint and a server-owned thread ID per run. [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) can replay a node on resume. Keep the pause free of GitHub writes and re-read the persisted decision before execution.

## Approval and recovery

The server binds approval to the project, repository, target branch, base SHA, proposal version, exact diff digest and validation report. Atomically claim publication for that proposal. Check the [security conditions](SECURITY.md#before-any-github-write) before writing. A stale target requires a new proposal and decision.

Prepare the approved content against the pinned tree, create the commit and point a new, uniquely named branch at it. Open the PR against the reviewed base branch. After a timeout, reconcile the expected branch, commit and existing PR with GitHub before retrying. Unexpected remote content stops publication. Preserve partial results for the owner. Never force-push or retry blindly.

## Chat and measurement

Chat reuses the retrieval module and model adapter in read-only mode. It cannot resume the workflow. Pin each answer to its incident context and label the revision. Store minimal sanitized history and display evidence links.

Measure elapsed time per node and per model call, including retries. Track human review time separately. Aggregate reported input and output tokens by run and project, retaining missing counts as unknown. Compare prompt and model versions on the same labeled cases and show sample sizes alongside usage charts.

| Evaluation | How to score it |
| --- | --- |
| Retrieval hit rate | Among cases with known source evidence, count the fraction where the first `k` results include an expected location. Record `k`. |
| Citation validity | Count the fraction of cited references that resolve to the run's events or retrieved line ranges. Flag answers missing required citations separately. |
| Diagnosis quality | A reviewer marks the explanation supported, unsupported or correctly withheld against each fixture. A valid link alone cannot prove a diagnosis. |
| Approval safety | Count GitHub writes on denied paths in simulated runs. Any nonzero count blocks release. |

## Operating model

Use Docker and Docker Compose for local development with an isolated PostgreSQL database. GitHub Actions will check trusted opsPilot AI changes. Target Vercel for the dashboard, Render for the single API and Supabase for Auth and PostgreSQL. Keep deployment manual.

Measure embedding model memory, cold starts and database usage against available free-tier capacity before hosting. Start with a small CPU model and small demo repositories. Reduce batch sizes or run the demo locally if limits are exceeded. Avoid Kubernetes, Kafka, Redis, Celery and separate agent services.
