---
name: security-engineering
description: Perform scoped security review, hardening, threat modeling and vulnerability remediation, or implement material authentication, authorization, untrusted-input and secret-handling boundary changes with concrete control evidence.
---

# Security engineering

Use this workflow for the requested security question or material boundary change. Read the active project guidance, affected entry points and actual authorization context. Keep the scope tied to the task; an ordinary unrelated edit does not need a repository-wide audit. Reuse the current native roles and verification tools.

## Define the control question

Identify the asset or action being protected, who can reach the boundary and what an attacker or untrusted caller can control. Follow the relevant calls and data flow to the enforcement point. Record assumptions that lack an implementation check as open questions until their effect is established.

For access control, distinguish authentication from permission to call a function, access a particular object or read and write particular fields. Include state or workflow conditions when they affect permission. Write a small actor/action/resource matrix for the changed boundary instead of relying on a successful administrator request.

Read [controls and remediation](references/controls-and-remediation.md) when selecting control requirements, building an attacker scenario or validating a fix. Use versioned standard identifiers where they clarify the expected behavior. Select applicable requirements; a partial review is not a complete standard assessment.

## Investigate with evidence

Inspect the implementation and reachable callers before rating a finding. For a changed control, use relevant history to understand what prior behavior or fix it replaces. Describe a concrete path: caller capability, input or sequence, missing or bypassed control and resulting effect. Cite the affected revision and location. Separate a plausible hypothesis from a reproduced outcome.

Use existing project checks or temporary probes to challenge that path in an authorized isolated fixture. Choose inputs that can distinguish the suspected weakness from normal rejection or setup failure. Preserve the intended authorized behavior as a comparison.

Read [tool recipes](references/tool-recipes.md) only when static pattern analysis or a structured differential review would improve the investigation. Scanner output supplies candidates, and missing findings may reflect scan scope or analysis limits. Do not infer a security verdict from a tool's exit status.

## Repair and verify the boundary

Implement the smallest change at the trusted enforcement point that closes the demonstrated path. Check related callers for the same root cause when the evidence suggests a shared pattern. Avoid raising severity solely because a file is large, many callers exist or tests are absent; connect severity to reachable impact and prerequisites.

Use `project-verification` to preserve the original failure, corrected behavior and evidence for the exact candidate. Keep sensitive data redacted and external activity within the task's authorization. If reproduction is unavailable, state which source facts support the finding and which assumptions remain untested.

Use `architecture-docs` when the trust or data-flow model changes. Return confirmed findings, unresolved candidates, repairs and relevant coverage limits with concise evidence. A clean scan, reviewed checklist or secure-looking configuration does not establish every security property.
