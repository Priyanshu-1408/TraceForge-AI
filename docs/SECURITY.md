# Security requirements

These are design requirements for the MVP. No controls have been implemented or tested yet. The most important failure cases are disclosure across projects, execution of untrusted code and GitHub writes beyond the owner's decision.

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
- Use TLS for remote traffic, restrict browser origins and redirects, and protect cookie-authenticated mutations against cross-site requests. Rate-limit ingestion and costly model and indexing operations by project.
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
