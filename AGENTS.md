# Working on opsPilot AI

These instructions apply to the entire monorepo and every future implementation step. Preserve the developer's existing work. Treat the [project specification](docs/PROJECT_SPEC.md) as the product contract, the [architecture](docs/ARCHITECTURE.md) as the system design and the [security requirements](docs/SECURITY.md) as constraints on every feature.

## Work one step at a time

1. Read [progress](docs/PROGRESS.md) and the relevant part of the [development plan](docs/DEVELOPMENT_PLAN.md). Inspect the actual files, callers, tests, configuration, migrations and pending changes that relate to the request. Check for more specific instructions in the affected directories.
2. Identify the requested outcome, acceptance checks and boundaries. Resolve material conflicts before editing. The roadmap does not authorize starting later steps.
3. Implement only the requested scope. Prefer the smallest maintainable change that fits existing patterns. Avoid unrelated refactors, speculative abstractions, new services and unrequested scaffolding.
4. Add or update appropriate tests. Execute the relevant checks below, inspect the results and fix regressions introduced by the change. Review the final diff for scope, accidental data exposure and generated files.
5. Update `docs/PROGRESS.md` and write the learning note described below. Keep affected contracts and setup instructions accurate. Verify links and commands against the actual repository.
6. Report what changed, the exact checks run, actual outcomes, missing prerequisites and remaining limitations. Stop at the requested boundary. Do not push, open a PR or deploy as a side effect of implementing a step.

## Design and coding conventions

- Keep one modular FastAPI backend, a Next.js App Router frontend and a lightweight Python SDK in one repository. Use one LangGraph workflow with four specialized AI nodes. Keep approval and GitHub execution under application control. Avoid microservices, Kubernetes, Kafka, Redis and Celery.
- Use clear domain names, small functions and explicit dependencies. Add comments for non-obvious constraints. Reuse existing tooling and lockfiles. Justify new dependencies with a concrete requirement.
- **Python** — use type hints, `snake_case` functions and modules, and `PascalCase` classes. Validate boundaries with Pydantic. Keep routes thin, business rules in their owning modules and persistence in SQLAlchemy. Use Alembic for schema changes. Review generated migrations and document data impact.
- **TypeScript** — use strict types, `PascalCase` components and `camelCase` functions. Prefer Server Components by default. Use client components for interactivity, TanStack Query for client-side server state, Tailwind CSS and shadcn/ui for accessible UI, and Recharts for metrics. Handle loading, empty, denied and error states.
- **Boundaries** — keep vendor clients behind small adapters. Use UTC timestamps, stable identifiers and bounded timeouts. Retry only operations that are safe to repeat. Keep the SDK independent of backend internals and isolate delivery failures from the monitored application.
- **AI** — version prompts and output schemas. Validate outputs and tool arguments in code. Preserve evidence references, report uncertainty and capture latency, token usage and evaluation outcomes without retaining raw prompts in telemetry.

## Security rules

- Never hardcode or commit credentials, real event payloads, source snapshots or private prompts. Use environment configuration, sanitized fixtures and server-only secrets. Scrub sensitive content before storage, logging and model calls.
- Verify caller identity and project access on every operation, including retrieval and workflow resume. Separate SDK ingestion, Supabase login and GitHub App authorization. Use least privilege.
- Treat logs, source, chat, model output and diffs as untrusted data. Never run, import, install, build or test connected repository code. Keep validation static and bounded. Never grant a model shell, arbitrary network or GitHub write access.
- Require an explicit authorized human decision on the exact validated proposal before **any** GitHub write. Recheck permissions, target, base commit and patch identity. Changes invalidate approval. Never merge, push to the base branch or deploy to production.

## Testing expectations

- Choose checks from the actual project manifests and CI configuration. Add focused unit tests for new behavior and regression tests for fixes. Include relevant failure, authorization and isolation cases.
- Exercise changed API and database contracts with integration tests against an isolated test database. Check migrations on disposable data. For UI changes run applicable type, lint, component and interaction checks. For SDK changes verify delivery failures leave the host application usable.
- Use deterministic fixtures and fake GitHub and model clients by default. Test malformed outputs, missing evidence, rejected or stale approvals and safe retries. Assert zero external writes on denied paths. Run only trusted opsPilot AI tests.
- Run the narrowest relevant suite first, then broader checks when shared contracts change. For documentation-only work check links, consistency and examples. Distinguish passed, failed, skipped, blocked and unrun checks. Never claim an unexecuted test passed.

## Required implementation records

For **every implementation step**, update `docs/PROGRESS.md` with the step number, date, status, scope, actual checks and outcomes, blockers and next action. Use the plan's two-digit number. Keep partial work visible and update the same entry when resuming it.

Create `docs/learning/STEP_XX.md` for that step, starting with `STEP_01.md`. Create the directory if absent on a fresh checkout. Write for a developer learning the system. Include all nine sections, marking anything inapplicable with a reason.

1. **Concepts used** — explain the ideas through this change.
2. **Changed files** — list paths and responsibilities.
3. **Important functions and classes** — describe real entry points and contracts.
4. **Data flow** — trace one input through the system, including failures.
5. **Architecture decisions** — record trade-offs and scope boundaries.
6. **Commands to run** — give working directories, prerequisites and reproducible commands. Identify which ran and their results.
7. **Manual verification steps** — include expected observations and actual verification status.
8. **Known limitations** — state gaps, risks and deferred work.
9. **Suggested learning exercises** — offer small, safe experiments.
