# PostgreSQL data model and jobs

[Architecture](ARCHITECTURE.md) · [REST contracts](API_CONTRACTS.md) · [Security](SECURITY.md)

Use one PostgreSQL database with pgvector. These are logical entities and transaction rules for future SQLAlchemy models and Alembic migrations. The diagrams split the same schema into two views for readability. Repeated entity names refer to the same records.

## Monitoring and source data

```mermaid
erDiagram
    AUTH_USER ||--o{ PROJECT : owns
    PROJECT ||--o{ INGEST_KEY : issues
    PROJECT ||--o{ INCIDENT : groups
    PROJECT ||--o{ EVENT : receives
    INCIDENT o|--o{ EVENT : collects
    PROJECT ||--o{ REPOSITORY : connects
    REPOSITORY ||--o{ SOURCE_INDEX : snapshots
    SOURCE_INDEX ||--o{ CHUNK : contains
    AUTH_USER {
        uuid subject PK
    }
    PROJECT {
        uuid id PK
        uuid owner_subject FK
        string name
    }
    INGEST_KEY {
        uuid id PK
        uuid project_id FK
        string key_digest
        timestamp revoked_at
    }
    INCIDENT {
        uuid id PK
        uuid project_id FK
        string environment
        string fingerprint
        bigint occurrence_count
        timestamp first_seen
        timestamp last_seen
    }
    EVENT {
        uuid event_id PK
        uuid project_id PK, FK
        uuid incident_id FK
        string environment
        string level
        timestamp occurred_at
        timestamp received_at
        jsonb redacted_payload
    }
    REPOSITORY {
        uuid id PK
        uuid project_id FK
        bigint installation_id
        bigint github_repo_id
        string base_branch
        string status
    }
    SOURCE_INDEX {
        uuid id PK
        uuid project_id FK
        uuid repository_id FK
        string commit_sha
        string model_version
        string chunker_version
        string status
    }
    CHUNK {
        uuid id PK
        uuid project_id FK
        uuid index_id FK
        string path
        string symbol
        int start_line
        int end_line
        vector embedding
    }
```

- `AUTH_USER` represents the external Supabase subject. Store a stable owner reference, never a copy of the user's password. A project is the tenant boundary. One owner may own several isolated projects.
- An event's primary key is `(project_id, event_id)`. Its incident reference is nullable for context logs. Store the sanitized payload digest to distinguish a duplicate from a conflicting reuse of the ID.
- Uniquely group incidents by `(project_id, environment, fingerprint)`. For a fresh failure, insert the event, increment or create its incident with an atomic upsert and link the event in the same transaction. Use indexes on project, incident and receipt time for priority windows and on project, environment, correlation ID and receipt time for context.
- Enforce at most one active repository binding per project using a partial unique index. Retain revoked binding IDs only as necessary for audit and deletion. Keep encrypted GitHub user grants separate from public repository metadata.
- Uniquely identify a source snapshot by project, binding, commit, embedding model and chunker version. Within it, upsert chunks by path and line range. Store sanitized text and a content digest alongside the embedding. Start with a B-tree on project and snapshot plus exact distance ranking over the filtered rows.

## Investigation and decision records

```mermaid
erDiagram
    PROJECT ||--o{ JOB : schedules
    INCIDENT ||--o{ RUN : investigates
    SOURCE_INDEX ||--o{ RUN : grounds
    RUN ||--o{ CHAT_TURN : contextualizes
    RUN ||--o{ MODEL_CALL : measures
    RUN ||--o{ EVALUATION : scores
    RUN ||--o| PROPOSAL : suggests
    PROPOSAL ||--o| VALIDATION : checks
    VALIDATION ||--o| DECISION : reviewed
    DECISION ||--o| PUBLICATION : authorizes
    RUN {
        uuid id PK
        uuid project_id FK
        uuid incident_id FK
        uuid index_id FK
        string thread_id UK
        string status
    }
    PROPOSAL {
        uuid id PK
        uuid run_id FK
        string base_sha
        string diff_digest
        text diff
    }
    VALIDATION {
        uuid id PK
        uuid proposal_id FK
        string verdict
        jsonb checks
        string review_etag
    }
    DECISION {
        uuid id PK
        uuid validation_id FK
        uuid actor_subject
        string outcome
        timestamp decided_at
    }
    PUBLICATION {
        uuid id PK
        uuid decision_id FK
        string branch
        string head_sha
        string pr_url
        string status
    }
    JOB {
        uuid id PK
        uuid project_id FK
        string kind
        uuid target_id
        string status
        timestamp available_at
        int attempts
        uuid lease_token
        timestamp lease_until
    }
```

Every project-owned row also carries `project_id` even where omitted for space. Add unique `(project_id, id)` parent keys and composite foreign keys for children. A run must reference both an incident and a snapshot from its own project. Scope evidence IDs, checkpoint lookups and chat history to that same run. FastAPI checks the owner as well as these database constraints. See [tenant isolation](SECURITY.md#tenant-isolation).

For the MVP a run has at most one immutable proposal. A revision starts a new run and references the earlier proposal for history. Unique constraints on proposal per run, report per proposal, decision per report and publication per decision prevent competing outcomes. Only a passing report can receive a decision and only approval can create a publication. Enforce these conditions inside the locked decision transaction.

`CHAT_TURN` stores the sanitized question, answer, status and citations. `MODEL_CALL` records per-attempt usage, including a nullable turn ID. `EVALUATION` records case, rubric version, scores and outcome for a synthetic run. Keep limited audit metadata for key changes, grants, decisions and writes. LangGraph's PostgreSQL checkpoint tables sit behind the owning run's opaque thread ID. They are never queried by a browser-provided thread ID.

## PostgreSQL-backed processing

One FastAPI process starts a single bounded polling loop during application startup. Run blocking embedding work off the HTTP event loop and keep concurrency at one job initially. On shutdown stop claiming work and release or let unfinished leases expire. This loop uses the same modules as HTTP requests and requires no separate service.

| Job kind | Target and creation point | Safe completion |
| --- | --- | --- |
| `index` | Snapshot ID created when the owner requests refresh | Upsert bounded batches and save progress. Publish the ready snapshot once the complete manifest is processed. |
| `investigate` | Run ID created with the pinned incident and source snapshot | Resume the last confirmed node. Finish at a durable review interrupt or terminal result. |
| `reply` | Chat turn ID created under a run | Persist one answer and its citations or a failure. Recheck grant before exposing the answer. |
| `publish` | Publication ID created in the approval transaction | Resume the exact approved thread. Reconcile remote state before any retry. |
| `purge` | Revoked binding ID after immediate access denial | Delete derived content in repeatable batches, retaining only permitted audit metadata. |

A job stores a typed target ID, retry timing, sanitized error code and lease data. Never enqueue executable text, credentials or raw prompts. Resolve each target through the corresponding module using both project and target ID. Recheck current ownership, grant and allowed state before work. A purge requires a revoked binding and performs no GitHub calls.

```mermaid
flowchart TD
    Q["Queued and due"] --> C["Claim in a short transaction"]
    C --> R["Running under a lease"]
    R -->|Confirmed result| D["Succeeded"]
    R -->|Transient failure or expired safe lease| A{"Attempts left?"}
    A -->|Yes| W["Queued with later available_at"]
    W --> Q
    A -->|No| F["Failed with reason"]
    R -->|Permanent failure| F
    R -->|Ambiguous GitHub write| U["Needs reconciliation"]
    R -->|Grant revoked| X["Cancelled"]
```

1. **Enqueue atomically.** Insert the domain record and its job together. Return `202` after commit. A failed transaction leaves neither. Use a unique live job per `(project_id, kind, target_id)`.
2. **Claim.** In a short transaction select the oldest due queued row ordered by `available_at, id` with `FOR UPDATE SKIP LOCKED` and a limit of one. Mark it running, increment attempts, assign a fresh lease token and expiry, then commit. Add a partial index on the queued ordering columns. Use [PostgreSQL row skipping](https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE) only for queue consumers.
3. **Execute.** Use database time. Start with a 90-second lease renewed every 30 seconds and shorter provider timeouts. Save bounded progress. Do not hold the claim transaction open during work. Stop starting side effects on lease loss.
4. **Finish conditionally.** Update the domain result and job together only while the running row still has the same unexpired lease token. A stale worker cannot overwrite a newer result. An investigation job may succeed with a run in `waiting_review`. Waiting consumes no runner capacity.
5. **Recover.** At startup and on each poll, reclaim expired safe jobs within their attempt budget. Treat an interrupted publish as uncertain until a read-only reconciliation establishes what happened. A lease cannot undo a request already sent to GitHub. Never promise exactly-once delivery.
6. **Stay small.** Back off idle polling from two to 15 seconds. A local wake-up after commit is optional. PostgreSQL remains authoritative after sleep. Track oldest due job, queue length, attempt count and processing duration. No work runs while the free host sleeps.

## Retry and idempotency policies

| Boundary | Retry policy | Duplicate protection |
| --- | --- | --- |
| SDK | At most three total attempts on timeout, `429` or `5xx`. Use short jittered delays outside the host request. Drop and count if the buffer or delivery budget is exhausted. | Reuse the event ID and identical body. The API counts a committed event once within its deduplication retention period. |
| Index, run and chat requests | Retry ambiguous client timeouts with the same `Idempotency-Key`. | Uniquely scope the key to subject, project, operation and parent for 24 hours. Store a normalized request digest and resource IDs with the job. Return the same IDs for matching input and `409` for conflicting reuse. |
| Read calls and safe jobs | Up to three job attempts total, with exponential delay and jitter starting at two seconds. Honor provider wait instructions. Release the lease and set `available_at` instead of sleeping in a transaction. | Checkpoint batches and node outputs. Avoid nested library retries. A lost model response may consume tokens twice, so meter each attempt. |
| Decisions | Repeating an identical decision returns its stored outcome. Conflicting decisions fail. | Strong review ETag, locked report and one decision per report. Only one publication record can be queued. |
| GitHub publication | Never retry uncertain writes blindly. Inspect the branch, expected commit and PR history first. | Use a deterministic branch, record confirmed identifiers and stop on ambiguity. Follow [publication recovery](INVESTIGATION.md#human-approval-and-pull-request). |

Invalid payloads, revoked grants, failed checks and stale snapshots are not transient failures. Automatic retries end on permanent errors or exhausted budgets. Show the reason and let the owner initiate fresh eligible work. An unknown publication outcome requires inspection before any further write. There is no generic public job replay endpoint.

## Rate and storage budgets

Start with deliberately small **application defaults**, independent of vendor quotas. Use atomic fixed-window counters in PostgreSQL keyed by project and operation, with per-key ingestion and per-subject UI limits. Check both key and project budgets to prevent bypass through key rotation. Bound unauthenticated requests by IP before expensive work and expire old counter rows.

| Resource | Initial limit | When exceeded |
| --- | --- | --- |
| Ingestion | 64 KiB per event, 60 submissions per minute per key, 120 per project | Reject oversized bodies with `413`. Return `429` with `Retry-After` for rate limits. |
| Owner reads | 120 requests per minute per subject and project | Back off status polling. Pause inactive tabs. |
| Indexing | One active index job and three refreshes per hour per project | Return the matching active resource for a replay. Throttle new work. |
| AI work | Five runs and 20 chat turns per hour per project | Keep monitoring usable. Report when the window resets. |
| Per investigation | Eight model requests including repairs and retries, six read-tool calls and a 4,000-token evidence budget per call | Stop with a budget reason. Never silently omit a failed validation. |

Use the stricter of local budgets and provider limits. Respect [GitHub retry and reset headers](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api) and [Groq throttling](https://console.groq.com/docs/rate-limits). A provider outage must not consume the ingestion allowance. A rate window can admit a burst near its boundary, acceptable for the demo.

For synthetic demos start with seven days of events and terminal jobs, 24 hours of command replay keys and the latest ready snapshot plus any still needed for active reviews. Keep event deduplication at least as long as the SDK retry horizon. Expire dependent evidence and invalidate reviews before deleting their sources. Apply project storage caps and verify purge behavior before handling real data.
