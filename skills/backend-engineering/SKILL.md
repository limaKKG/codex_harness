---
name: backend-engineering
description: Implement and diagnose backend APIs, stateful jobs, database migrations and transaction-sensitive business logic using explicit contracts, data invariants and observed state transitions.
---

# Backend engineering

Apply this skill to the requested service behavior. Read the project guidance, actual request or job entry point, persistence layer and existing verification commands. Keep the project's language, API style, database and deployment model unless changing one is part of the task. Reuse the current native team and its scoped ownership.

## Establish the state contract

Trace one relevant operation from caller input through authorization, business decisions, stored state and external effects. Identify which component owns each decision. State the observable contract: accepted inputs, successful result, failure response and what data may have changed when the caller receives an error or times out. For a job, include acknowledgement, retry and completion semantics.

Write the invariant that makes the change correct, such as one durable allocation per request or a total that remains consistent across records. Relate it to actual constraints, transaction boundaries or validation paths. A schema-valid response and a successful database call can still violate that invariant.

For API lifecycle, concurrent updates, retries or migrations, read [contracts and data](references/contracts-and-data.md). Use its relevant section to decide which state transitions need evidence. Follow the actual database version's behavior; an ORM transaction wrapper does not establish a particular isolation guarantee. Keep external effects separate from assumptions about database rollback.

## Implement and challenge the boundary

Make the smallest change that enforces the contract at its owning boundary. Consider concurrent callers and repeated delivery when they can reach the changed operation. Decide whether retries repeat a whole transaction, reuse an idempotency result or require recovery after an uncertain outcome. Avoid issuing an external effect twice merely because the response was lost.

For a migration, identify the schema states encountered by existing data and any old and new application versions that can overlap. Choose an upgrade and recovery path supported by those states. Destructive data changes need evidence about recovery; the existence of a reverse migration is not sufficient.

Use existing project checks first. Read [tool recipes](references/tool-recipes.md) when schema exploration or a disposable real dependency would improve evidence. These tools are optional and should fit the existing runtime. Keep generated probes temporary when the project prohibits persistent tests.

## Verify the result

Use `project-verification` to preserve the relevant journey, exact candidate and artifacts. Check the returned result together with stored state and observable side effects. Include invalid input, unauthorized access, duplicate execution, interruption or a competing transaction only where it can challenge the changed invariant. For a concurrency claim, capture the operation schedule and outcomes from independent sessions.

Inspect coverage and setup failures before interpreting a pass. A workload that never authenticates, reaches its producer operation or commits its competing transactions has not tested the intended behavior. For a fix, demonstrate the original failure and the corrected result under equivalent conditions.

Use `architecture-docs` if ownership or service boundaries change; use `security-engineering` when the task needs deeper security-boundary analysis. Return the implemented contract, invariant, tested revision and database state, observed results and unresolved limits. Distinguish source reasoning from executed behavior.
