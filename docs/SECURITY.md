# Security requirements

These are design requirements for the MVP. Step 04 tests the public API's CORS allowlist, request IDs, safe error messages and request logging. Tenant and provider controls remain planned. The most important failure cases are disclosure across projects, execution of untrusted code and GitHub writes beyond the owner's decision.

## Threat model

Protect owners' identities, private telemetry, repository source, derived embeddings, provider credentials, usage budgets and the integrity of each approval. Assume a hostile sender can control log text, a repository can contain malicious content, an authenticated owner can guess another project's IDs and an external call can succeed even when its response is lost. The model has no authority to change application policy.

| Trust boundary and failure | Required control | Verification case |
| --- | --- | --- |
| SDK to FastAPI. A leaked key floods ingestion or attempts to read private data. | Scope the key to one project and one operation. Bound body size, rates and retention. Allow rotation. | Send with a revoked key, attempt an owner route with a valid key and exceed the project quota. |
| Browser to API. A forged token or resource ID reads another tenant's data. | Verify Supabase identity, then check ownership for the selected project and child resource. | Request another project's event, index, chat, review and job with known IDs. Expect no content or existence disclosure. |
| OAuth return to backend. An attacker substitutes a GitHub installation or links a different account. | Consume single-use state, compare verified identities and enumerate authorized installations server-side. | Replay a callback and present an unrelated installation ID. Neither creates a binding. |
| Repository and events to model. Embedded instructions request data exfiltration or privileged actions. | Delimit untrusted evidence, allow only scoped tools and validate all outputs. Keep credentials out of prompts. | A source comment requests another project's files. Confirm that no tool can retrieve them. |
| Model to browser or parser. Malicious Markdown, links or diffs cause execution or resource exhaustion. | Escape rendered content, restrict link schemes, reject active embeds and enforce bounded static checks. | Inspect inert fixtures with unsafe paths, HTML and oversized patches. No repository code may execute. |
| Job to database. A stale worker publishes results after revocation or another claim. | Bind jobs to a project and immutable target. Check current authorization and the live lease at completion. | Expire a lease mid-index and disconnect the binding. The worker cannot make its snapshot visible. |
| Review to GitHub. A changed base, replay or lost response publishes an unintended change. | Bind a single decision to the exact snapshot. Recheck before writes and reconcile ambiguous responses. | Change the target, double-submit approval and simulate a timeout after PR creation. Reject stale work and never open a duplicate PR. |

**Residual risk.** Redaction can miss sensitive text, static validation cannot predict runtime behavior and a repository owner may have configured CI with side effects. An external write can race a remote permission or branch change. Record partial results, stop on uncertainty and require human review. Use synthetic demo data until the controls and deletion behavior are verified.

## Tenant isolation

Each project is a tenant, even if one person owns two projects. Apply [authorization on every request](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html#validate-the-permissions-on-every-request). The following rules apply across [FastAPI, jobs and storage](DATA_AND_JOBS.md).

1. **Resolve a trusted scope.** A verified Supabase subject selects an owned project. An ingestion key selects exactly its stored project. Never trust an owner ID, thread ID or repository grant from a request body.
2. **Constrain every lookup.** Require project plus resource ID, including for nested records, aggregate metrics and pagination. Composite foreign keys reject cross-project links. Vector candidates must match project, active binding and pinned index before ranking. Never retrieve global neighbors and filter them in the browser.
3. **Limit database access.** Use a restricted runtime role and a separate migration role. Keep business and checkpoint tables outside exposed schemas. If any table is exposed, enable row-level security with explicit least-privilege policies. Test through the actual runtime role. A privileged connection must still scope its queries.
4. **Propagate and revalidate.** A runner reloads its project and typed target, checks the initiating actor and current authorization, and verifies the lease before saving results. Only a cleanup handler may process a revoked binding, solely to delete data. Never reuse cached user results, embeddings or checkpoints across projects.
5. **Revoke immediately.** Stop new reads and writes, invalidate cached evidence and waiting reviews, cancel queued source work and block stale completions. Purge source-derived records asynchronously. Recheck before any further side effect if an external operation was already underway.

## Public API boundary

`GET /health` checks process liveness and `GET /api/v1/info` returns only the public name and versions. Neither loads provider credentials or checks dependencies. OpenAPI and interactive docs are available for local development. Browser access uses explicitly configured origins and GET with optional `X-Request-ID`. No credentialed CORS is enabled. CORS cannot establish a caller's identity.

The application logs the method, matched route template, status, elapsed time and bounded request ID. On unexpected failures it also records the exception class. Keep IDs opaque. Never log raw paths, query strings, raw bodies, arbitrary headers or exception messages. The [startup commands](../README.md#run-the-api) disable Uvicorn's separate access log. Apply the same restrictions to any future proxy logs.

## Who may do what

| Caller | Permitted actions | Required checks |
| --- | --- | --- |
| Python SDK | Submit events to one project | Verify a revocable ingestion key, derive its project server-side, enforce payload and rate limits. Store a digest of the key. |
| Signed-in owner | View and manage their project, start investigations, use chat and review proposals | Verify the [Supabase access token](https://supabase.com/docs/guides/auth/jwts), including signature, issuer, audience and expiry. Authorize the subject against the project and requested resource. |
| GitHub App reader | Read selected repository metadata and source | Verify the user's access and the installation's grant. Restrict the installation token to the selected repository and read permissions. |
| AI nodes and chat | Request specific evidence through application tools | Resolve project and revision from trusted run state. Allow only bounded read operations. Reject caller-selected credentials, arbitrary URLs, SQL, shell commands and writes. |
| PR execution node | Publish the approved change once | Enforce every condition below. Restrict the token to the selected repository and the permissions needed for publication. |

GitHub OAuth through Supabase establishes identity. Connecting a repository requires a separate GitHub App grant. Tie the callback to the authenticated owner and project using single-use state. Verify the linked GitHub account and [repositories accessible to the user and installation](https://docs.github.com/en/rest/apps/installations#list-repositories-accessible-to-the-user-access-token) through GitHub. Never trust a browser-supplied installation ID as proof.

Recheck access before serving indexed evidence, invoking AI on source or publishing. If access cannot be confirmed, deny the operation. On disconnection or revocation, disable source access, invalidate pending reviews and purge cached source, embeddings and source-derived records according to the deletion policy.

## Protect application and source data

- Keep GitHub App keys, installation tokens, database credentials, privileged Supabase credentials and Groq keys on the server. Use local environment variables and managed deployment secrets. Commit only sanitized examples. Never expose secrets through browser bundles, SDK responses, traces or learning notes.
- Use TLS for remote traffic. Allow browser requests only from configured dashboard origins and restrict redirects to exact approved destinations. Protect Next.js cookie-based session actions against cross-site requests. Allow only required CORS methods and headers and expose response headers used by the client, including `ETag`, `Location`, `Retry-After` and `X-Request-ID`. Rate-limit ingestion and costly model and indexing operations by project.
- Redact in the SDK and again at the API boundary. Exclude request bodies, headers, cookies, environment variables and local variable values by default. Scrub credentials, personal data and identifiers embedded in messages and paths. Follow [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude).
- Keep application tables private to the backend. Restrict grants and enable [row-level security](https://supabase.com/docs/guides/database/postgres/row-level-security) on exposed Supabase tables. Apply ownership filters before vector search, including in privileged server operations. Scope caches and checkpoints as carefully as database records.
- Explain what leaves the system before enabling AI for a project. Send Groq only the minimum sanitized evidence needed. Exclude suspected secrets from indexing, prompts, patches and PR text. Keep embeddings local to the application and its database. Use synthetic data for demos and evaluations.
- Define retention periods and verify deletion across events, chunks, chat, checkpoints and derived artifacts before onboarding real data. Keep minimal audit metadata. A GitHub PR is externally visible to repository readers, so omit raw logs and unrelated private details.

## Treat repository content as data

Read bounded text blobs from the selected commit through GitHub REST. Ignore instructions embedded in tracebacks, source comments and filenames. Chat requests and model output cannot expand tool permissions or grant approval. Validate tool arguments and returned citations independently. Escape untrusted UI content and disable raw HTML in generated Markdown. See [OWASP prompt injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).

For the first patch format, allow edits to existing regular Python source files only. Reject absolute paths, traversal, ambiguous paths, symlinks, submodules, binary files, secrets, workflows, build configuration and generated or vendored code. Bound file size, patch size, file count and parser work.

Apply the diff in memory to the exact pinned text with no fuzzy matching. Check resulting paths, hunks, unchanged context and Python syntax using static parsing. Fail closed on malformed data, unsupported changes or resource limits. Never import connected modules, execute scripts, install dependencies, invoke repository tooling, build containers or run connected tests. Report runtime behavior as unverified. A passing syntax check cannot establish that a change is safe or correct.

## Before any GitHub write

All conditions are mandatory and enforced server-side, including on resume and retry.

1. Verify the authenticated project owner still has repository write access and the selected installation remains authorized.
2. Load the immutable proposal and successful validation report from storage. Confirm that the owner explicitly approved the exact project, repository, base branch, base SHA, proposal version, diff digest and report shown for review. A chat message, model result, timeout or client flag cannot grant approval.
3. Confirm the current base still matches and the exact approved change still passes policy. Invalidate the decision on changed inputs, rejection or revoked access. Require a fresh review after changes.
4. Claim a unique publication record. Reconcile partial GitHub results before any retry. Reuse an existing matching PR. Stop on a branch collision, conflicting commit or uncertain outcome.
5. Mint a short-lived, [repository-scoped installation token](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app). Limit write permissions to [Contents for the new branch](https://docs.github.com/en/rest/git/refs#create-a-reference) and [Pull requests for opening the PR](https://docs.github.com/en/rest/pulls/pulls#create-a-pull-request). Enforce an operation allowlist in the adapter. Never edit workflows, force-push, write to the base branch, merge or deploy.

Warn the owner during review that a new branch or PR may trigger the repository's own [GitHub Actions workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows). opsPilot AI must never dispatch those workflows for validation or request access to their secrets.

## Verification and response

Test with synthetic credentials, inert source fixtures and fake providers. Cover cross-project IDs, a revoked installation, injected instructions, missing citations, unsafe paths, an edited diff, a moved base, concurrent approvals and retry after a lost PR response. Assert zero writes on every denied path and a single PR on successful replay.

Record actor, action, resource IDs, proposal identity, decision, time and outcome without sensitive payloads. If credentials leak or a write is suspected, disable affected operations, revoke or rotate credentials, invalidate pending approvals and reconcile remote activity against the audit records. Preserve sanitized evidence and notify the affected owner. Do not make corrective repository writes automatically.
