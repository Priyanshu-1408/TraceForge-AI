# opsPilot AI project specification

**Stage — planned Python MVP.** Inspired by Sazabi and Sonarly, opsPilot AI aims to help a developer answer three questions after a failure. What broke? What evidence explains it? Which change is worth reviewing?

## User and scope

The primary user maintains a Python application on GitHub. They want to see recurring failures in one place, investigate without manually assembling every log and source excerpt, and retain control of repository changes.

The initial design assumes one owner and at most one selected repository per project. Monitoring works before a repository is connected. Investigation is user-initiated to keep model usage predictable. These are starting choices for a solo build, open to revision as the workflow is tested.

An **event** is one log record or captured exception. An **incident** groups related failures. A **run** is one investigation of an incident against a specific evidence set. A **proposal** is an immutable candidate patch against a target commit. Validation produces a separate report tied to that proposal. A new run preserves the history of earlier decisions without inheriting approval.

## MVP acceptance criteria

Each row describes an observable outcome for the completed MVP. No row represents a shipped capability.

| ID | Capability | Acceptance check |
| --- | --- | --- |
| F01 | Python SDK | Send a log and a captured exception with project credentials, event IDs, UTC times, environment and optional release and correlation IDs. The API rejects invalid credentials and malformed payloads. Delivery failures leave application behavior intact. |
| F02 | Detection and priority | Group matching failures, show count, first and last occurrence, priority and reason. Replaying one event ID does not increase the count. Different projects and environments remain separate. |
| F03 | Repository connection | Sign in with GitHub through Supabase Auth, authorize a GitHub App installation and choose an accessible repository. An unselected or revoked repository cannot be read or written. |
| F04 | Source indexing | Index supported Python source at a known commit. A search result identifies the repository, commit, path, symbol where available and line range. Results from another project or revision are excluded. |
| F05 | Incident investigation | Start a run from an incident. Combine sanitized exceptions, related logs, traceback locations and retrieved code. Show which revision was used and flag uncertainty about the deployed version. |
| F06 | Root cause | Explain the likely failure mechanism, cite event IDs and source lines, and separate observations from inference. If evidence is insufficient, report the gap and stop before proposing a fix. |
| F07 | Patch proposal | Display a minimal reviewable diff against a pinned base, the rationale for each affected file, assumptions and risks. Generating the diff performs zero GitHub writes. |
| F08 | Validation | Verify path policy, exact applicability and Python syntax without executing connected code. Show each check, blockers, residual risks and suggested maintainer tests. A failed or incomplete check blocks approval. |
| F09 | Human decision | Show the target repository, branch, base commit, entire diff and validation report. Only the authorized owner can explicitly approve or reject. Rejection, changed inputs or lost access prevent publication. |
| F10 | Pull request | After approval, create a dedicated branch, commit the approved changes and open one GitHub PR. Show its URL or a recoverable error. A repeated request cannot create a second PR. |
| F11 | Debugging chat | Ask a follow-up in the incident context. Return a grounded answer with references or explain missing evidence. Chat cannot approve proposals, change project settings or write to GitHub. |
| F12 | AI evaluation and usage | Inspect run and node outcomes, model and prompt versions, duration, input/output tokens and evaluation results. Distinguish unavailable usage from zero. Compare results on repeatable synthetic cases. |

## Incident behavior

Start with a transparent rule the developer can verify. Capture exceptions and error or critical logs as failures. Lower-level logs provide context. Match context using project, environment, a bounded time window and a correlation ID when available. Label weaker time-only matches.

Group by project, environment, error kind and normalized in-application traceback locations. For a log without a traceback, use its logger and normalized message template. Remove volatile identifiers and timestamps from the grouping key. Preserve differences between functions and exception types.

For the first demo, assign **P1** if the incident has at least one critical event or at least five distinct failures received in the last five minutes. Assign **P2** to other incidents. Recompute priority as the window moves. Show the triggering rule alongside any AI triage recommendation. This threshold is a provisional product default.

## End-to-end demonstration

Use synthetic checkout data and a simulated GitHub repository by default. A live demonstration requires an explicitly authorized repository and approval of the exact patch before any write.

1. Send five distinct exceptions from the same failing call within three minutes, one retry and one related informational log. Expect one P1 incident with five failures and linked context.
2. Investigate the checkout error. Confirm that the failing call and a caller can be located at the cited commit. Remove that evidence in a separate fixture and verify that the report explains the gap.
3. Ask why a missing coupon is suspected. Compare the chat citations with the original trace. Inspect the proposed change and verify the report marks runtime tests as **not run**.
4. Reject one proposal and simulate a changed base on another. Confirm zero writes on both paths. Approve a fresh, validated proposal and retry publication. Expect a single PR URL and no merge.
5. Review model usage, elapsed time and evaluation results. Verify that a second project cannot retrieve the first project's data, even with known incident or run IDs.

## Quality and limits

- **Reliability** — ingestion remains usable when GitHub or Groq is unavailable. Indexing and investigation expose incomplete work and allow bounded retries.
- **Evidence quality** — use fixtures with expected locations, acceptable diagnoses and cases that require abstention. Track retrieval hit rate, valid citations, supported diagnoses, patch check outcomes and unsafe writes. An unsafe write is a release blocker.
- **Cost and privacy** — bound event size, files, context, calls and retries. Minimize retained data and disclose what leaves the system. See [security requirements](SECURITY.md).
- **Excluded** — monitoring non-Python applications, executing connected code, autonomous merging, production deployment, distributed agents and additional orchestration infrastructure. Static checks cannot establish runtime correctness.

See the [architecture](ARCHITECTURE.md) for mechanisms and the [development plan](DEVELOPMENT_PLAN.md) for delivery order.
