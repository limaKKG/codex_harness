---
name: design-quality
description: Create and review web or mobile UX/UI through a design brief, rendered comparisons, real user journeys and independent visual review. Use for interface creation, interaction changes and design-quality assessments.
---

# Design quality

Keep the current conversation as coordinator and use the existing designer, builder and independent reviewer remits. Apply this workflow to the requested interface scope. A small component change needs its affected states checked; a backend or model-only task needs no design exercise. Read the active project guidance and reuse its design and verification tools.

## Establish the design contract

Maintain a concise brief in the project's existing design documentation or the run's artifacts. Record target users, the outcome they need, relevant web or mobile surfaces, input methods, critical journeys, constraints and observable acceptance. Separate user evidence from desk research and hypotheses. Identify which decisions are fixed and which remain open.

Inspect the current rendered product, its components and design tokens, and relevant reference interfaces. Preserve a visual baseline for the affected views with viewport, content fixture and state identified. For a new interface, establish a reviewable reference direction or prototype before expanding implementation. State the intended hierarchy, typography, spacing, color roles, controls and feedback using the project's visual language. Connect design choices to the user's task and the agreed references. Generic claims such as “beautiful” or “SOTA” are not acceptance evidence.

Choose the states and sizes that can change the outcome. Cover the critical path and relevant loading, empty, validation, error, success and recovery states. On web, check layout, readable content and interaction at the agreed narrow and wide viewports. On mobile, include relevant touch, safe-area, scrolling and keyboard behavior. Check accessible names, focus, keyboard operation and contrast where they affect the assigned flow. Identify unavailable devices or assistive-technology checks explicitly.

Consolidate unresolved product or taste choices into one review packet with concrete alternatives, a recommendation and inspectable previews. Ask the user through the coordinator only when that choice affects the result and existing guidance or evidence cannot resolve it. Continue independent work while that decision is pending in the same run.

## Build and inspect the real surface

Pass the brief, references, state coverage and owned paths to the existing builder. Reuse project components and tokens and keep implementation within the requested change. Use `architecture-docs` when a user journey changes service boundaries, data flow or failure handling; keep the visible flow and the service contract consistent.

Use the installed `project-verification` skill to maintain the feature map and executable journeys. Exercise the actual browser, simulator or device with the project's driver or available host tools. Establish which candidate and service instance are being tested. Capture the affected states and critical actions at the agreed sizes, retaining artifact paths, content fixtures and the exact candidate revision. Inspect the rendered captures as well as the interaction results. A screenshot does not establish task completion, and a build or health-check pass does not establish visual quality.

Compare baseline and candidate under the same view, state, content and viewport. Check whether the primary task is understandable and achievable, hierarchy and spacing support it, controls behave consistently, and errors or interruptions have the agreed recovery. Report observed friction and evidence for each acceptance criterion. A captured file, automated score or favorable model description does not replace inspection of the requested surface.

## Review, repair and recheck

Give an independent reviewer the brief, exact candidate, relevant baseline and real artifacts. Evaluate functional journey results and visual/usability acceptance separately. Record each unmet criterion with user impact, expected and observed behavior, an artifact or reproducible action, severity and owning task. Distinguish a blocking defect from an optional preference. Missing required visual or device evidence remains unverified and blocks acceptance; recording the gap alone is not a pass.

Route demonstrated defects to their owner through the existing product-team review and same-run repair workflow. After repair, inspect the changed states again and rerun affected journeys on the new revision. Preserve unaffected acceptance and compare the new evidence with the prior finding. Correct an invalid driver when its defect is demonstrated; do not weaken the design contract or replace a valid failing check to obtain green.

Continue until the agreed criteria pass and independent review accepts, or a configured resource limit or unresolved decision prevents progress. Record the best verified candidate, remaining findings and next action when stopping early. Promote repeated demonstrated failures into the project's components, tokens, feature map or permitted checks so later work can reuse the correction.

Deliver the reviewed revision, tested surfaces and viewports, journey results, visual verdict, before/after artifact links and remaining coverage limits. Keep build success, observed usability and user approval of a design choice distinct. This workflow guides the native team; it does not make the generic verification runner a visual judge or establish design superiority without a relevant comparison.
