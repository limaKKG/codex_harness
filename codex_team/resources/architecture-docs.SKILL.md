---
name: architecture-docs
description: Create and maintain reviewable service architecture, data flows and implementation plans as Mermaid source with local Pele diagrams. Use when building a new service, changing service boundaries, or explaining the agents' proposed architecture.
---

# Architecture documentation

Read the active AGENTS.md, current architecture documents and the actual entry points before drawing the system. Preserve the project's existing documentation structure. For a new service, start with the user's scope and explicitly mark the design as proposed. Separate implemented behavior, proposed changes and unresolved assumptions.

Use `team architecture init` only when the project lacks a model. Maintain `docs/architecture/architecture.json` with the service name, status, summary, relevant source paths, Mermaid diagrams and consequential decisions. The template is a starting point, not evidence that the repository has been analyzed.

Make the smallest useful set of diagrams: system context and external actors, service/component boundaries and persistent stores, and a critical request or background-job sequence. Add deployment boundaries, failure/recovery paths or an experiment pipeline when the task needs them. Label interfaces, data ownership and important trust boundaries. Avoid a giant diagram that hides the decision.

Use the locally installed Pele renderer through `team architecture setup` and `team architecture render`. Setup installs the pinned optional renderer in the project's managed tool directory. Rendering produces a local HTML view and a manifest; it requires no hosted diagram service. Preserve the editable Mermaid source in the model and link the rendered view and decision record from project guidance.

Show the user the proposed architecture and alternatives when a consequential scope or design decision needs their input. Continue independent discovery and implementation that does not depend on the choice. Persist the decision in the same team run, and update the diagram before handing an interface to parallel builders. A diagram is a reviewable plan, not an approval by itself.

Run `team architecture check` after relevant source changes. Source fingerprints identify documentation that needs review; they do not prove that a diagram is semantically correct. Trace each material boundary to the implementation, update diagrams and decisions, render again, and have an independent reviewer compare the resulting view with the actual service. Keep obsolete alternatives marked as superseded rather than presenting them as current architecture.
