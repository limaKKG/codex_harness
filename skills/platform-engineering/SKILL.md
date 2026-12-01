---
name: platform-engineering
description: Implement and diagnose deployment, CI, infrastructure configuration, service observability, recovery and operational performance through verified artifact identity, rollout signals and runtime evidence.
---

# Platform engineering

Read the project's runtime, delivery configuration and operating guidance. Identify the requested outcome and the environment it concerns. Reuse the existing deployment and observability tools, native roles and verification driver. A single-host service can use this workflow without adopting a cluster, cloud provider or infrastructure framework.

## Bind the change to the running service

Establish the source revision, built artifact or image identity, effective configuration and actual target instance. Trace how a reviewed change reaches that instance, including any automation that can reconcile or overwrite it. Separate a proposed configuration from a plan, an applied change and observed service behavior.

Define success in terms of the affected operation: requests served, jobs completed, data retained, alerts delivered or a measured performance target. Select the smallest useful set of signals and a time window that can reveal the relevant failure. State conditions for continuing, stopping or recovering the rollout before changing the environment.

Read [deployment and recovery](references/deployment-and-recovery.md) for delivery, IaC, runtime or recovery changes. Inspect the exact final plan and target when a tool separates planning from execution. External mutations follow the user's existing authorization; a tool or skill does not expand it.

## Execute and observe

Apply the bounded change through the project's supported path. Keep the artifact, configuration and observed instance identifiable throughout the rollout. Exercise the affected user or operator journey, then inspect service signals and dependencies. A successful build, process start, orchestration sync or readiness response proves only its own condition.

Read [observability and latency](references/observability-and-latency.md) when adding telemetry, diagnosing a runtime problem or measuring performance. Confirm that instrumentation emits data through the intended pipeline and reaches the actual backend. Choose measurements that distinguish the changed service or version from unrelated activity.

For a staged rollout, compare relevant populations and absolute service objectives over a suitable window. For a small deployment without a control population, state that attribution is limited and use the strongest practical before/after evidence. Avoid treating synthetic traffic as observed production behavior.

## Establish recovery and delivery evidence

Choose recovery according to the actual controller and data model. Check whether automatic reconciliation can restore the failed configuration, whether previous code can read new data, and whether a database or external effect survives application rollback. A written rollback command is a plan until its relevant behavior is exercised.

Use `project-verification` for executable journeys and evidence receipts. Keep failed attempts and unresolved operational gaps visible. After a repair, recheck the affected path on the new artifact; retain earlier evidence with its original identity.

Use `architecture-docs` when deployment boundaries, service dependencies or recovery paths change. Return the delivered revision and target, actions actually executed, observed service outcomes, measurement conditions and recovery evidence. Keep local verification, remote deployment and production validation distinct. Update existing operational instructions only where the demonstrated behavior has changed.
