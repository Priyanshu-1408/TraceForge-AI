# opsPilot AI architecture

**System design.** One FastAPI application owns all business decisions. It accepts telemetry independently of GitHub and Groq. A developer starts an investigation when needed. A validated proposal waits for explicit approval before the application can write to GitHub.

Start with one owner per project, one active repository per project, small Python repositories and a handful of concurrent dashboard users. Step 04 implements the FastAPI foundation with public liveness and service metadata. Monitoring, persistence, authorization and AI workflows remain planned.

| Design guide | What to look for |
| --- | --- |
| [This overview](#system-boundaries) | Module ownership, dashboard, sessions, ingestion, grouping, deployment and trade-offs |
| [Investigation and publication](INVESTIGATION.md) | GitHub App connection, indexing, retrieval, four AI nodes, review and PR recovery |
| [Data and jobs](DATA_AND_JOBS.md) | Entity relationships, tenant keys, transactions, leases, retries, idempotency and limits |
| [REST contracts](API_CONTRACTS.md) | Credentials, endpoints, request and response shapes, errors and polling |
| [Security](SECURITY.md) | Trust boundaries, threats, isolation tests and write restrictions |
| [Product specification](PROJECT_SPEC.md) | User-visible acceptance criteria and the checkout example |

## System boundaries

```mermaid
flowchart TB
    SDK["Python app with SDK"] -->|Redacted event and key| API
    Web["Next.js dashboard"] -->|Bearer token and JSON| API
    Web <-->|Sign in and refresh| Auth["Supabase Auth"]
    subgraph Backend["One FastAPI deployment"]
        API["HTTP routes"] --> Services["Business modules and LangGraph"]
        Runner["In-process job runner"] --> Services
    end
    Services <-->|Records, vectors and jobs| DB[("PostgreSQL and pgvector")]
    Services <-->|GitHub App| GitHub["GitHub REST API"]
    Services <-->|Sanitized context| Groq["Groq API"]
```

The dashboard and SDK share a versioned API. The runner calls the same Python services as the routes. The application stores records, embeddings, LangGraph checkpoints and jobs in one PostgreSQL database. No internal HTTP calls, message broker or independent agent deployments are required.

## Backend modular monolith

The backend lives in `backend/`. The `app.main:create_app` factory loads Pydantic Settings and mounts the unversioned health router and the `/api/v1` router. Incoming HTTP requests pass through request ID and JSON logging middleware, CORS, then the central exception boundary before dispatch. The reverse path adds CORS and request ID headers to application errors. The two public endpoints use no external providers.

For future protected endpoints, FastAPI dependencies will establish identity and an authorized project context. Thin routes parse Pydantic contracts and delegate to services. Services own transactions and call narrowly scoped SQLAlchemy queries. Alembic owns schema changes.

| Module | Owns | Public boundary |
| --- | --- | --- |
| Identity and projects | Supabase identity verification, project ownership, key digests and revocation | Resolve an owner or an ingest-only project. Never treat an SDK key as a user. |
| Monitoring | Event redaction, deduplication, incident grouping, priority and context | Accept one event atomically. Provide scoped incident queries and evidence sets. |
| Repositories | GitHub App authorization, repository selection and the REST adapter | Verify live access, resolve revisions and fetch safe blobs. Expose a separate restricted publication adapter only to the execution node. |
| Retrieval | Chunking, local Sentence Transformers embeddings, index status and search | Build and query one authorized snapshot. Return citations with results. |
| Investigations | Run state, one LangGraph workflow, model adapter and incident chat | Read scoped evidence, produce typed findings and candidates. Chat has no transition or write tools. |
| Review and publication | Static validation policy, immutable review snapshots, decisions and publication attempts | Accept a decision under lock. Let execution recheck the approved snapshot and reconcile external results. |
| Operations | PostgreSQL jobs, usage counters, audit metadata, model-call metrics and evaluation summaries | Schedule bounded handlers and record outcomes. A queued ID never grants permission. |

Keep domain decisions in their owning module. For example, the graph asks monitoring for related events and retrieval for citations. It cannot run SQL or obtain a GitHub token. The runner supplies a job identity and reloads current domain state. Shared code is limited to configuration, database sessions, identity context and typed errors. Keep transactions short and release connections before network calls, embedding work or human review.

## Frontend and sessions

The dashboard in `frontend/` will use Next.js App Router and TypeScript. Server Components render layouts and the initial authenticated shell. Next.js handles sign-in, the [PKCE code exchange](https://supabase.com/docs/guides/auth/sessions/pkce-flow), cookie refresh and sign-out through [Supabase SSR](https://supabase.com/docs/guides/auth/server-side). Client components issue authenticated requests directly to FastAPI. Route guards improve navigation. FastAPI makes every authorization decision.

| UI area | Client responsibilities |
| --- | --- |
| Project setup and settings | Show the one-time ingestion key, repository grant, selected branch and index state. Clear the displayed key when leaving the page. |
| Incident list and detail | Filter by environment, show the server's priority explanation and page through redacted occurrences. Keep the incident usable during model outages. |
| Investigation and chat | Track job and run status, show revision, evidence and uncertainty, and ask read-only follow-ups. |
| Review | Show the exact target, complete diff, check results, risks, external CI warning and separate approve and reject buttons. After a stale response discard the old review and reload. |
| Usage | Plot API-provided durations, token counts and scored cases with Recharts. Show missing data explicitly. |

Use Tailwind CSS and shadcn/ui with keyboard-accessible controls and textual status labels. TanStack Query keys include subject, project, resource, revision where relevant and filters. Poll active work with backoff, pause in background tabs and stop on review or terminal states. Invalidate affected queries on mutation. Clear cached content on logout, account changes or revoked access. Never cache tokens in query keys, persist private query data to disk or statically render authenticated responses.

```mermaid
sequenceDiagram
    actor U as Owner
    participant W as Next.js and browser
    participant S as Supabase Auth
    participant G as GitHub OAuth
    participant A as FastAPI
    participant D as PostgreSQL
    U->>W: Sign in
    W->>S: Start OAuth with PKCE
    S->>G: Request identity
    G-->>S: Authorized identity
    S-->>W: Return authorization code
    W->>S: Exchange code with verifier
    S-->>W: Session and access token
    W->>A: Project request with bearer token
    A->>A: Verify signature, issuer, audience and expiry
    alt Invalid session
        A-->>W: 401 before database access
    else Verified subject
        A->>D: Query project and resource for this subject
        D-->>A: Scoped records or empty result
        A-->>W: Authorized response or 404
    end
```

Reject invalid tokens before querying project data. A client may refresh an expired session once. Retry only a safe read or a mutation with replay protection. Keep Supabase session handling separate from the [GitHub App grant](INVESTIGATION.md#connect-a-repository). Next.js holds no application database credentials, privileged Supabase key, GitHub App key or Groq key.

## SDK ingestion and incident grouping

The independently installable client in `sdk/` will capture log records and exceptions without importing backend packages. Capture metadata and in-application frames, omit locals and request bodies, redact secrets and assign an event ID **before** the first attempt. Use a small bounded memory buffer and short timeouts. A full buffer, exit or prolonged outage can lose events. Surface a local drop counter without recursively reporting SDK errors or changing how the host handles an exception.

```mermaid
sequenceDiagram
    participant H as Python app
    participant S as SDK
    participant A as FastAPI monitoring
    participant D as PostgreSQL
    H->>S: Log record or exception
    S-->>H: Return after bounded local capture
    S->>A: POST /api/v1/events with stable event ID
    A->>A: Limit size, verify key, validate and scrub
    A->>D: Begin and insert unique project event
    alt New failure
        A->>D: Upsert scoped incident and link event
    else New context log
        A->>D: Keep event without incident
    else Same ID and same sanitized payload
        A->>D: Leave counts unchanged
    end
    D-->>A: Commit
    A-->>S: 201 recorded or 200 duplicate
```

Invalid requests stop before storage. An ID collision with different data returns `409`. A transaction failure rolls back the event and incident together. A lost acknowledgement permits a replay of the same payload. There is no model call or asynchronous grouping delay on this path.

```mermaid
flowchart TD
    E["New sanitized event"] --> K{"Exception or ERROR / CRITICAL?"}
    K -->|No| C["Context only"]
    K -->|Yes| F{"Application frames?"}
    F -->|Yes| T["Error type and normalized path / function pairs"]
    F -->|No| L["Error type, logger and message template"]
    T --> I["Group within project and environment"]
    L --> I
    I --> N["Update total and first / last receipt"]
    N --> P{"Critical or at least five failures in five minutes?"}
    P -->|Yes| H["P1 with reason"]
    P -->|No| M["P2 with reason"]
```

Use a versioned fingerprint. Select the innermost application frames in stable order. Strip machine-specific prefixes and exclude line numbers, timestamps and request IDs from the fingerprint. Keep the original sanitized line locations as evidence. For messages normalize volatile IDs while preserving the error type, logger and meaningful text. Include project and environment in the unique key.

Use database receipt time for the rolling five-minute window and keep client occurrence time for display. Compute priority on reads from recent failures so it can fall without another event. Both the critical check and the count use this window. Display any AI recommendation separately. Link nearby context within the same project and environment by correlation ID. Label time-only matches as weak evidence.

In the [checkout example](PROJECT_SPEC.md#end-to-end-demonstration), five unique exceptions, one identical retry and one informational log yield six stored events, one incident and five failures. After the five-minute window empties the count remains five and the incident drops to P2.

## Deployment and limits

Run the dashboard, API and an isolated PostgreSQL database with pgvector locally using Docker Compose. Use a separate development Supabase Auth project or verified test identities in isolated tests. GitHub Actions checks trusted opsPilot AI code and migrations. Keep hosted demo releases manual. No automatic merge or production deployment.

| Target | Free-tier constraint and design response |
| --- | --- |
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | Keep the dashboard and session callback short. Browser clients poll the API directly. Long jobs never depend on a web function remaining alive. Check plan eligibility and usage before sharing a demo. |
| [Render Free](https://render.com/docs/free) | A web service can sleep after 15 minutes without inbound traffic and loses local files on restart. Jobs stop during sleep. Startup resumes due work and expired leases. Cold starts can exhaust SDK retries. Do not promise continuous monitoring or use artificial keep-alive traffic. |
| [Supabase Free](https://supabase.com/pricing) | The listed database allowance is 500 MB and inactive projects can pause. Limit source snapshots and event history, keep connections few, monitor actual table sizes and verify availability before a demo. |
| [Groq](https://console.groq.com/docs/rate-limits) | Account and model quotas vary. Limit requests, tokens and retries. Surface throttling and leave monitoring available while investigations wait. |

These provider limits can change. Verify them before hosting. Use synthetic data until the [retention and deletion controls](SECURITY.md#protect-application-and-source-data) are tested. Load one pinned CPU embedding model lazily. Measure peak memory with the API and a real index batch together. If the model does not fit, demonstrate the full stack locally and mark hosted indexing unavailable. Never silently send source to another embedding provider.

## Decisions and when to scale

Use these provisional thresholds to decide what to measure and revisit during the demo.

| Decision | Alternative and cost | Signal and first change |
| --- | --- | --- |
| FastAPI owns business logic | Duplicating domain routes in Next.js creates two authorization paths. Separate services add network and release overhead. | If a module dominates latency, profile it and isolate its slow work inside the same codebase first. |
| Group on ingest | Deferred grouping reduces request work but creates a delay and more recovery states. | If database lock waits dominate ingestion latency under demo load, tune the incident upsert and indexes before deferring aggregation. |
| One PostgreSQL runner | In-memory tasks lose pending work on restarts. A separate always-on process adds cost. | If the oldest due job regularly waits over a minute while awake, measure per-kind time and try smaller batches. If work must run through idle periods, use always-on hosting before adding concurrency. |
| Exact pgvector search on a scoped snapshot | An approximate index adds memory and recall trade-offs. | If scoped retrieval exceeds a one-second p95 on representative data, check query plans and snapshot size, then benchmark an approximate index against labeled retrieval cases. |
| Poll while a view is active | Streaming adds persistent connections and reconnection logic. | If polling dominates API requests, lengthen intervals or batch status reads first. |
| One shared database | Per-project databases multiply migrations, connections and cost. | At 70% of the storage allowance, check retention and remove expired data before increasing the plan. A stronger isolation requirement calls for a separate design review. |

Revisit these decisions using measurements from the [job and usage records](DATA_AND_JOBS.md). Kubernetes, Kafka, Redis, Celery and microservices are outside this design.
