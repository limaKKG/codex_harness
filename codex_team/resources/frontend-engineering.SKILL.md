---
name: frontend-engineering
description: Implement and debug browser application behavior, component architecture, client/server state and measured frontend performance. Use for web features and refactors; use design-quality for visual direction and mobile-engineering for native runtime behavior.
---

# Frontend engineering

Work through the existing builder and reviewer remits, scoped ownership and run ledger. Preserve the project's framework, package manager, component system and deployment shape. A frontend task does not authorize a framework migration or host tool configuration change. Read project restrictions before adding dependencies, checks or artifacts.

## Map behavior before changing structure

Identify the affected user action and observable result. Inspect the current browser flow, route, component boundaries and data contract. Record which state belongs to the URL, local interaction, shared client cache or server; identify the authoritative value after reload or retry. A filter that should survive a shared link has a different contract from a temporarily open popover.

Read [web runtime](references/web-runtime.md) when changing navigation, asynchronous behavior, component boundaries or browser verification. Trace requests as a dependency graph before parallelizing them. Specify the relevant loading, empty, validation, error, success and recovery transitions. Account for stale responses, repeated actions and cancellation where the actual flow can encounter them.

Keep reusable presentation separate from state implementation where that resolves demonstrated coupling. Reuse existing components and tokens. Prefer a small explicit interface over spreading mode flags and effects through unrelated components; do not introduce a provider or abstraction without a concrete reuse or ownership need.

## Implement for the installed stack

Inspect framework and runtime versions before applying API advice. Preserve server/client boundaries, request ownership and cache scope. Check whether code executes during server rendering, hydration or only in the browser before using browser storage, reading layout or sharing mutable state.

For a React or Next.js composition/performance concern, read [React performance](references/react-performance.md). Load it only for that stack and select rules supported by the installed version. Begin optimization with an observed bottleneck and baseline. Check the first screen and first meaningful action when startup, a client boundary or motion changes. Do not promise source-reported speedups for this application.

Use installed `design-quality` when the change affects layout or interaction quality, including when evaluating compatible shadcn/ui, Aceternity UI or Astryx components. Use `architecture-docs` when it changes service contracts or failure handling. Keep their artifacts connected to the same candidate rather than creating a second review process.

## Prove the browser outcome

Run the project's relevant existing build, type and lint checks, then exercise the changed journey in a real browser. For changed UI, use the installed `project-verification` browser handoff to record the exact candidate, service instance, fixture, actions and evidence. Existing browser automation or host tools take precedence over adding a runner; the runtime reference provides an optional local Playwright recipe.

Assert user-visible outcomes and relevant persistence, not just callback invocation or component state. Include reload, history navigation, direct entry or recovery when the feature contract depends on them. If a mock replaces a service, state exactly which integration remains unverified. Inspect affected visual states and keyboard/focus behavior through the design workflow.

For performance work, compare the same workload, build mode, browser and data before and after the change. Preserve traces or profiles that explain the improvement and any tradeoff. Report implementation, rendered behavior and measured performance separately.

Hand the exact candidate and evidence to the existing independent reviewer. Repair demonstrated defects and rerun affected checks on the repaired revision. Respect restrictions on persistent tests; existing checks or temporary exercises can supply evidence without adding repository test files. Missing required runtime evidence remains unverified.
