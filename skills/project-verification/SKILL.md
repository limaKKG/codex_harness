---
name: project-verification
description: Create or maintain a project's executable verification profile and feature map, exercise real user journeys, and compare changes with independent benchmark cases. Use when establishing an autonomous verification loop or validating product behavior, including Playwright and browser journeys.
---

# Project verification

Inspect the project's actual runtime, entry points and existing test or browser tooling. Read the active AGENTS.md and project constraints. Select representative journeys from the requested outcome. For each, state what feature exists, how a user reaches it and what observable result proves it works.

For web UI changes and final browser checks, read [Browser journey](references/browser-journey.md) for role-based actions, optional Playwright MCP exploration and the local state capture helper. Use the actual project driver and keep missing evidence visible.

Create or maintain `.codex-team/verification.json` using the installed `team verify` profile contract. Reuse the project's real driver commands. A profile names the surface, optional local server start argv and loopback readiness URL, source paths, and journeys with an ID, title, argv, expected exit and required evidence filenames. Write artifacts beneath the per-journey `CODEX_TEAM_ARTIFACTS` directory supplied by the runner. A web or mobile journey needs actual browser or device interaction. Source inspection and an HTTP health check alone do not establish UI behavior.

Keep human navigation, preconditions, selectors, expected outcomes and cleanup in `.codex-team/feature-map.md` or the existing project documentation. Derive each service instance and port from the workspace or allocate an unused local port. Prove that the driver is connected to that instance. Avoid reusing the user's browser data or shared development server as a disposable test environment.

Run `./.codex-team/bin/team verify --profile .codex-team/verification.json`. Inspect its receipt and artifacts. Fix the driver or feature map when reality disagrees, then rerun the affected journey. Preserve known coverage gaps. A configured driver pass is evidence for that driver's checks, and screenshots still need visual review.

For a bug fix, show that the check detects the old defect and passes the fix. Where an important invariant is easy to express, use property checks or a deliberately broken variant to challenge the verifier. Use a formal model when it materially helps with concurrency or algorithmic correctness, and identify the assumptions and source revision that connect model to code. Respect the project's restrictions on persistent test files.

Use `team benchmark --spec EXTERNAL.json --baseline BASE --candidate CANDIDATE --repeat 3 --output RESULT.json` for a frozen executable comparison. Keep acceptance cases outside the candidate repository, hold the brief and model budget constant for workflow comparisons, and inspect the artifacts independently. A higher implementation score alone does not prove one orchestration policy outperforms another. For model-judged design comparisons, blind model labels and candidate order and keep the rubric hidden from authors. Report performance, quality, failures, elapsed time and actual host-exposed usage separately.

Maintain the profile and map when source interfaces, routes, run commands or user journeys change. Promote repeated demonstrated corrections into executable constraints with actionable messages. Keep project-specific architecture choices in that project's code and tooling.
