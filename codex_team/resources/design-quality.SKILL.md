---
name: design-quality
description: Create and review web or mobile UX/UI through a design brief, rendered comparisons, real user journeys and independent visual review. Use for interface creation, interaction changes, component systems and design-quality assessments.
---

# Design quality

Keep the current conversation as coordinator and reuse the existing designer, builder and independent reviewer remits. Apply this workflow to the requested interface scope: an isolated control needs its affected states checked; a backend-only change needs no design exercise. Read project guidance and reuse its design and verification tools.

## Establish the design contract

Record the target users, outcome, web or native surfaces, input methods, critical journey, constraints and observable acceptance in existing project documentation or run artifacts. Separate user evidence from desk research and hypotheses. Identify fixed decisions and unresolved choices.

Inspect the rendered product, components, tokens and relevant references. Preserve a baseline with its content, state and viewport identified. For a new interface, establish an inspectable direction or prototype before expanding implementation. Explain hierarchy, typography, spacing, color roles, controls and feedback in terms of the user's task. Read [interface systems](references/interface-systems.md) when defining a visual direction, component family or token/theme relationship. Novelty and labels such as “beautiful” do not establish acceptance.

Select states and sizes that can change the outcome, including relevant loading, empty, validation, error, success and recovery behavior. On web, include readable layouts at agreed narrow and wide sizes. On native mobile, include relevant touch, safe areas, scrolling and keyboard behavior. Read [accessible interactions](references/accessible-interactions.md) for affected controls, forms and navigation; web ARIA and native accessibility require different evidence.

Consolidate unresolved product or taste decisions into one packet with concrete alternatives, a recommendation and previews. Ask through the coordinator only when the choice affects the result and existing guidance cannot resolve it. Continue independent work while it is pending.

## Build and inspect the surface

Pass the brief, references, state coverage and owned paths to the existing builder. Reuse project components and tokens. Use installed engineering skills for browser or native implementation details; use `architecture-docs` when the journey changes service boundaries, data flow or failure handling.

Use the installed `project-verification` workflow for feature maps and executable journeys. Establish the exact candidate and service instance, then exercise the actual browser, simulator or device with the project's driver or available host tools. Keep content fixtures, viewport/device identity and artifact paths with the results. Respect project restrictions on persistent tests and artifacts.

Inspect captures as well as action results. Compare baseline and candidate under matching content, state and size. Check whether the task is understandable and achievable, hierarchy supports it, controls behave consistently and interruptions have the agreed recovery. A screenshot does not establish completion; build success does not establish visual quality.

## Review and repair

For web audits and changes to browser-facing interactions, use the relevant rows in [web interface review](references/web-interface-review.md). Record the same evidence for implementation and independent review. Use the platform-specific checks for native surfaces.

Give an independent reviewer the brief, exact candidate, baseline and real artifacts. Keep functional, visual/usability and accessibility verdicts distinct. Record unmet criteria with user impact, expected and observed behavior, reproducible evidence, severity and owner. Separate blocking defects from optional preferences. Missing required visual or device evidence remains unverified and blocks acceptance.

Route demonstrated defects through the existing same-run repair workflow. Recheck changed states and affected journeys on the repaired revision while preserving unaffected acceptance. Correct a proven driver defect; do not weaken valid failing criteria. Continue until agreed criteria and review pass, or a configured limit or unresolved decision prevents progress.

Deliver the reviewed revision, tested surfaces, journey results, visual verdict and before/after artifacts. If stopping early, identify the best verified candidate, remaining findings and next action. Promote repeated demonstrated failures into components, tokens, the feature map or permitted checks. Keep observed usability, build results and user approval of a design choice distinct.
