# Investigation, review and publication

[Architecture](ARCHITECTURE.md) · [API contracts](API_CONTRACTS.md) · [Security](SECURITY.md)

This design follows one developer investigating a recurring checkout exception. Only the last execution step can modify GitHub. Each preceding step must be useful even if the process stops there.

## Connect a repository

Supabase login proves who is using opsPilot AI. Connecting private code requires separate GitHub App installation and user authorization. The owner installs the App for selected repositories through GitHub. FastAPI then starts the [GitHub App user authorization flow](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app).

```mermaid
sequenceDiagram
    actor O as Owner
    participant W as Dashboard
    participant A as FastAPI
    participant G as GitHub
    participant D as PostgreSQL
    O->>G: Install App for selected repositories
    O->>W: Connect repository
    W->>A: Start authorization for owned project
    A->>D: Save short-lived state bound to subject and project
    A-->>W: Return authorization URL
    W->>G: Redirect for GitHub App user consent
    G->>A: Redirect browser to callback with code and state
    A->>D: Consume matching state once
    A->>G: Exchange code and verify GitHub account
    A->>D: Save protected user grant if identities match
    A-->>W: Redirect to fixed settings page
    W->>A: List accessible repositories
    A->>G: Query user installations and repositories
    A-->>W: Return eligible choices
    W->>A: Select installation, repository ID and base branch
    A->>G: Recheck user access, App grant and branch
    A->>D: Save one active binding
```

Compare the stable GitHub user ID with the verified Supabase linked identity. Reject mismatches, replayed state and arbitrary return URLs. Never treat an [installation ID in a redirect](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/about-the-setup-url) as authority. Keep user and refresh credentials encrypted server-side with keys outside the database. Reauthorize if a grant cannot be refreshed safely. Never persist a short-lived installation token in a job.

Before reading source or returning derived content, verify ownership, the user's current GitHub permissions and the installation's continued access. Request a repository-scoped read token for indexing. An outage blocks source-dependent actions without deleting evidence as if access had been revoked. Confirmed revocation or disconnect disables the binding immediately, cancels pending work, invalidates reviews and schedules deletion. Reconnecting creates a new binding, so previous runs cannot silently use a different repository.

For the MVP, refresh explicitly and recheck access at use time. This avoids a webhook receiver. The trade-off is delayed discovery of changes between visits. If webhooks become necessary, verify signatures over the original body and deduplicate delivery IDs before handling them.

## Index and retrieve evidence

```mermaid
flowchart TD
    A["Refresh authorized repository at pinned SHA"] --> B["Queue index and select safe Python blobs"]
    B --> E["Redact and split by symbol or line window"]
    E --> F["Embed and checkpoint each batch"]
    F --> H{"Complete snapshot?"}
    H -->|No| X["Resume later or fail with reason"]
    H -->|Yes| I["Publish ready snapshot atomically"]
    J["Incident and related events"] --> K["Verify current access and pin ready snapshot"]
    I --> K
    K --> L["Match traceback paths and symbols"]
    K --> M["Rank scoped chunks by vector distance"]
    L --> N["Deduplicate, bound context and attach citations"]
    M --> N
```

1. **Pin.** Persist the installation binding, repository ID, base branch, commit SHA, embedding model version and chunking version. Read the Git tree and blobs only at that commit. Reject truncated listings and record excluded paths by reason. Never clone a working tree, follow a symlink or import code.
2. **Index.** Start with at most 100 eligible files, 64 KiB per file and 2 MiB of source per snapshot. Exclude secrets, generated files, vendor trees and binary content. If the eligible set exceeds the budget, ask the owner to use a smaller demo repository. Do not label a partial index ready.
3. **Embed.** Use a pinned CPU Sentence Transformers model without repository-supplied plugins. Split sanitized text at class and function boundaries or overlapping line windows. Preserve one-based inclusive line numbers. Upsert each batch under the snapshot identity. An incomplete rebuild must never replace a working snapshot. A model or dimension change requires a new compatible index.
4. **Retrieve.** When starting a run, check the selected branch head against the ready snapshot. If it moved, request a refresh. Pin the run to one snapshot and a set of sanitized event IDs. Prefer exact traceback paths and symbols, then rank by cosine distance with pgvector within the same project, binding and snapshot. Merge overlapping ranges, reserve space for the failing frame and start with at most six excerpts.
5. **Ground.** Each source citation contains a chunk ID, repository ID, SHA, path and line range. Each log citation names a scoped event ID. Validate citations against the evidence actually supplied to the model. A plausible filename alone carries no evidentiary weight. Mark a missing deployed SHA as unknown. A known mismatch permits a qualified diagnosis only. Require a matching revision in a new run before proposing a patch.

For example, a trace shows `coupon.strip()` at `orders/checkout.py:42`. An optional argument in a retrieved caller suggests one route to `None`. Without a correlated event confirming that route, describe it as a hypothesis. If no safe change follows from the evidence, stop and identify the missing observation.

## One LangGraph workflow

Four specialized AI nodes share one typed state. Human approval and GitHub PR execution are two **non-AI control nodes** in the same graph. There is no agent-to-agent network protocol.

```mermaid
flowchart TD
    Start["Owner starts a run"] --> T
    subgraph AI["Four AI nodes"]
        T["1. Triage Agent"] -->|Sufficient context| I["2. Investigation Agent"]
        I -->|Supported diagnosis| F["3. Fix Agent"]
        F -->|Candidate diff| V["4. Validation Agent"]
    end
    T -->|Missing context| S["Insufficient evidence"]
    I -->|Unsupported| S
    I -->|Revision mismatch| B["Diagnosis only"]
    F -->|No safe patch| N["No proposal"]
    V -->|Check failed or incomplete| C["Blocked by policy"]
    V -->|Checks pass| H["Human approval interrupt"]
    H -->|Reject| R["Rejected"]
    H -->|Explicit approval| P["GitHub PR execution"]
    P -->|Confirmed| D["Published PR link"]
    P -->|Stale or unauthorized| X["Publication blocked"]
    P -->|Unknown outcome| U["Needs reconciliation"]
```

| Node | Inputs and allowed operations | Validated outcome |
| --- | --- | --- |
| Triage | Read counts, priority, representative trace and recent context | Failure pattern, urgency rationale and search hints. Preserve the deterministic incident priority. |
| Investigation | Use bounded read tools for related events, source search and line ranges | Observations, likely cause, alternative explanations, uncertainty, citations and evidence gaps. |
| Fix | Read the supported diagnosis and cited pinned text | One minimal unified diff, affected paths, rationale, risks and suggested maintainer tests. The server computes proposal identity. |
| Validation | Application code runs path, size, applicability and Python syntax checks. The model reviews fit and explains risks. | Immutable per-check report, remaining risks and `runtime_tests: not_run`. The deterministic policy has veto power. |

Use the OpenAI-compatible Python SDK with Groq's `openai/gpt-oss-120b`. Separate tool-enabled requests from the final [structured output request](https://console.groq.com/docs/structured-outputs). FastAPI supplies tool scope, validates arguments and validates results with Pydantic. Permit one schema repair inside the budget. An invalid result after that fails the run. A model cannot approve, alter scope or choose an execution target.

Keep graph state small. Store IDs for project, incident, run, snapshot, evidence, proposal and report, plus typed findings, remaining budgets and the current node. A server-created thread ID ties each run to its PostgreSQL checkpoint. Reconstruct authorized inputs at every resume. Never checkpoint credentials or unbounded prompts. Persist completed outputs by run and node so replay can reuse them.

## Human approval and pull request

```mermaid
sequenceDiagram
    actor O as Owner
    participant A as FastAPI
    participant D as PostgreSQL
    participant X as Graph execution
    participant G as GitHub
    X->>D: Persist checks and interrupt checkpoint
    X->>D: Mark waiting_review and finish investigation job
    A-->>O: Complete review snapshot and ETag
    O->>A: Submit decision with If-Match
    A->>A: Authenticate, authorize and compare snapshot
    alt Rejected
        A->>D: Record rejection and close run
    else Stale or unauthorized
        A-->>O: Block request and require a new review when needed
    else Approved
        A->>D: Atomically save decision, publication and job
        A-->>O: 202 with job and run IDs
        X->>D: Claim job, reload decision and resume thread
        X->>G: Recheck permissions, base and remote state
        alt Eligible and no conflicting result
            X->>G: Prepare approved commit and create a new branch
            X->>G: Open PR against reviewed base
            X->>D: Save confirmed PR number and URL
        else Stale, conflicting or uncertain
            X->>D: Stop writes and record reason
        end
    end
```

**Pause.** Persist the validated proposal and checkpoint before exposing the review. A waiting run holds no job lease, connection or open HTTP request. If interrupted between checkpoint and state update, recovery must reconcile the checkpoint before showing or accepting a decision. [LangGraph may replay an interrupted node](https://docs.langchain.com/oss/python/langgraph/interrupts). Keep the interrupt free of external writes.

**Decide.** Show the entire diff, project, repository, branch, base SHA, proposal version, report, unperformed tests and possible external CI effects. Bind the strong review ETag to this immutable snapshot including the diff digest and report identity. Authenticate the owner, check live access and compare the stored snapshot under a row lock. Record the actor, timestamp and decision. Rejection makes the run terminal and its checkpoint ineligible for resume. Only approval queues the resume job. No public resume, commit or merge endpoint exists.

**Publish.** The execution node reloads the decision and applies the [write conditions](SECURITY.md#before-any-github-write) before side effects. Construct a commit with the reviewed base as parent and the approved file bytes. Create a unique branch such as `opspilot/<proposal-id>` pointing at it. Never overwrite a pre-existing branch. Recheck base and expected head before opening the PR. Record each confirmed remote identifier. Keep the PR body free of raw logs, secrets and unrelated source. Never merge or deploy.

**Recover.** GitHub and PostgreSQL cannot share a transaction. After a lost response, inspect the expected commit, branch and matching PRs in all states, including closed PRs. Adopt an exact matching result. Continue only a provably missing step under a valid decision. A conflicting branch, ambiguous outcome or expired write lease stops automatic writes and requires reconciliation. If the base moves after a branch was created, report the partial result and require a new proposal. Do not rewrite or delete the branch automatically.

## Chat and evaluations

Incident chat uses a read-only handler with the same authorized snapshot and retrieval limits. It can cite events and chunks or explain missing context. It cannot resume an interrupt. Recheck access before returning past answers.

Record model and prompt versions, node, outcome, latency and reported input/output tokens per attempt, including retries. Unknown usage stays null. Separate queue delay, processing time and human review time. Evaluate labeled synthetic cases using retrieval hit rate at a recorded `k`, valid citation fraction, missing required citations, reviewer-scored diagnosis quality and correct abstention. Record denominators and model versions. Any GitHub write on a denied path blocks release.
