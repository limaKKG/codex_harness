---
name: product-team
description: Coordinate native Codex, Claude Code or Antigravity subagents for scoped research, implementation and independent verification, with durable tasks and local delivery. Use for delegated work, continuing saved runs or explicit SOTA mode requests for autonomous product teams.
---

# Product team

When the user explicitly requests SOTA mode or a persistent, unattended product team, read the [controller workflow](references/controller.md#sota-mode). Start one `team run --sota --background` with the requested goal and limits, or resume its existing run. Report the run ID, status and evidence. Never add `--release` without explicit release authorization.

For native work, keep the current conversation as coordinator. Use the host's native subagent tools so the user can inspect each worker. This skill explicitly requests delegation for independent work and review. Use the native role selector when available. Otherwise spawn a named task with the corresponding role instructions. A role filename alone does not create an agent.

Read the active project AGENTS.md, the requested scope, and `./.codex-team/bin/team context`. Keep AGENTS.md a concise map to maintained architecture, commands and verification knowledge. Update durable project facts when your change makes them stale. Read only the deeper guidance needed for this task.

Before splitting the work, define observable outcomes for the original request. Keep those outcomes available to the final auditor. Completed subtasks do not establish completion when a required user outcome remains unverified.

For a focused change use one builder and an independent reviewer. Keep a small, tightly coupled component with one builder even when its files span several specialties. Parallelize work when independent ownership or distinct verification hypotheses justify the coordination. Only activate product, design, legal, growth or finance work when the requested outcome needs it. Use `team roster` for specialist remits. For complex work let stream leads propose scoped tasks and interface contracts, with the coordinator owning the final dependency graph and integration.

Use the automatic skill suggestions from `work start` and the task-specific selections in `work plan`. Check them against the intended outcome. Supply a task’s optional `skills` array to correct ambiguous or unwanted matches. Use `team capabilities --for "brief"` for a preview and read [capability selection](references/capabilities.md) when assigning specialist work. Select the skills needed for the task outcome, then load their conditional references. Pass the returned `skill_guidance` paths and resource roots, input artifacts and domain acceptance to the worker and reviewer. Require them to read each selected entrypoint and use the relevant methods. The same role can use different skills; a skill does not create an agent, install a tool or require another team stream.

Prefer fresh context for independent leaf workers when the host supports it. Send the scoped task packet, interface decisions and source references. Let workers return concise evidence and paths to larger artifacts. Forward full transcripts only when their contents are necessary for the next decision. Keep routine coordination on the compact task status; read the full saved board when resuming or resolving a dependency.

Use [native workflow](references/native.md) for the executable task ledger and host-specific delegation. Read [research](references/research.md) when web evidence matters, and [verification](references/verification.md) when creating or maintaining a project's real-surface verification workflow. The installed `project-verification` skill establishes the executable profile and feature map. Use [unattended controller](references/controller.md) only when the user requests a separate background controller.

For a new service or a change to component boundaries, use `architecture-docs` to produce a proposed design the user can inspect, then maintain its diagrams and decisions as implementation changes. Use `research-lab` and the native scientist role for model training, scientific hypotheses and reproducible experiments. The optional OpenResearch engine records and runs local experiments without replacing native task orchestration. Ordinary coding tasks need neither research infrastructure nor a new architecture exercise.

Use `design-quality` for UX/UI work that needs a design contract, responsive states and independent inspection of the actual interface. Reuse the designer and builder roles. For a consequential decision with competing proposals, use the bounded [consultation workflow](references/consultation.md); preserve evidence and unresolved dissent rather than treating agreement as correctness.

Check the saved model routes and available host slots before dispatch. Use the [native dispatch instructions](references/native.md#dispatch-and-handoff) to match each task, review and audit to a supported host assignment. With automatic scheduling, review and integrate completed work to release its share of capacity. Refresh with `work show RUN --compact` between steps. Keep the full claim and relevant evidence in each handoff. Record requested routes separately from models and usage reported by the host.

Keep the same run ID through questions, retries and context compaction. Continue independent work while a decision is pending. Consolidate material questions and use the host's in-turn question mechanism when available. Save unanswered questions, decisions, useful evidence and the next action in the ledger before yielding. Resume from `work show`, not by creating a replacement plan.

Acceptance requires observable results, an independent review and checks on the delivered revision. Route demonstrated defects to their owner and repeat the affected checks. Stop when the acceptance contract is met, a configured limit is reached or a genuine blocker needs user input. Provide the branch, evidence and remaining limitations. External publication or deployment follows the user's actual authorization.
