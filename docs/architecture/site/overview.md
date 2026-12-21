# Codex Team architecture

implemented

The native coordinator receives eligible tasks, capacity-aware recommendations and queues for review and integration. The host dispatches agents. The separate unattended controller runs tasks as dependencies succeed. Both select focused methods and keep scoped work, evidence and recovery in a local ledger.

## Team, evidence and optional engines

The host selects domain guidance and spawns native roles. An optional model profile supplies role settings for Codex and task settings for the separate unattended controller. Each workflow isolates changes and verifies delivery.

```mermaid
flowchart TB
  U[Operator in Codex or Claude] --> C[Native coordinator]
  C --> K[Discovered capability catalog]
  K --> S[Per-task skill selection and overrides]
  S --> L
  S --> J
  S --> T[Scoped native specialists]
  C --> T
  M[Split or adaptive routing] --> C
  M --> J[Unattended controller]
  J --> W
  C <--> L[(Local task and evidence ledger)]
  T --> W[Isolated implementation and review]
  W --> V[Runtime checks and fresh audit]
  V --> D[Reviewed local delivery]
  T -.-> O[OpenResearch: local experiments]
  T -.-> P[Pele: architecture documents]
```

## A change from task to accepted delivery

The coordinator can dispatch independent work as slots open. This sequence follows a single task. Submission makes its author slot available. Integration makes its results available to dependents.

```mermaid
sequenceDiagram
  participant C as Native coordinator
  participant B as Builder
  participant R as Independent reviewer
  participant L as Local ledger
  participant A as Fresh final auditor
  C->>L: Plan owned paths and dependencies
  L-->>C: Eligible tasks and dispatch advice
  C->>B: Spawn and claim an isolated task
  loop Until review passes or revision budget ends
    B->>L: Seal candidate and evidence
    L-->>R: Exact commit and submission token
    R->>L: Independent verdict for this token
    opt Revision required
      L-->>C: Blocking findings
      C->>B: Scoped correction and acceptance
    end
  end
  C->>L: Integrate approved submission
  loop Until acceptance or repair budget ends
    C->>L: Run preserved required checks on fresh snapshot
    L-->>C: Checked SHA, runtime digest and receipts
    opt Required checks passed
      C->>A: Spawn fresh audit of exact checked revision
      A-->>C: Verdict and independent evidence
    end
    alt Check failure or audit defect
      C->>L: Append scoped repair in same run
      C->>B: Repair assignment and failure evidence
      B->>L: Seal corrected candidate
      L-->>R: New immutable revision and token
      R->>L: Independent approval for new revision
      C->>L: Integrate reviewed repair
    else Required checks and fresh audit passed
      C->>L: Finish with fresh auditor ID and checked SHA
      L-->>C: Reviewed branch, report and evidence
    end
  end
```

## Unattended repair and recovery

Independent owners can work concurrently. A repair preserves dependency order through unaffected writers. It refreshes intermediate evidence needed by the next owner and rechecks affected reads on the final revision. Git integration remains serialized.

```mermaid
flowchart TB
  F[Rejected delivery] --> P[Select repair owners]
  P --> Q[Preserve dependency order]
  Q --> R[Refresh required read results]
  R --> W[Build and review ready repairs in parallel]
  W --> I[Record integration intent]
  I --> G[Integrate under lock]
  G --> D[Publish repair receipt and current handoff]
  D --> H{More owners?}
  H -->|Yes| R
  H -->|No| T[Refresh affected reads on final revision]
  T --> V[Run acceptance again]
  S[Resume a pending integration] --> M{Matching Git marker?}
  M -->|Yes| D
  M -->|No| Q
```

## A bounded experiment with native review

The experiment engine receives a saved local command. The scientist and verifier remain visible native agents; the backend starts no nested coding-agent session.

```mermaid
sequenceDiagram
  participant S as Native scientist
  participant A as Research adapter
  participant O as Headless OpenResearch
  participant V as Independent verifier
  S->>A: Baseline, command and runtime limit
  A->>O: Register isolated experiment
  O-->>A: Experiment ID and branch
  A-->>S: Owned branch and worktree
  S->>S: Commit experiment changes
  S->>A: Execute recorded experiment
  A->>O: Start local run
  A->>A: Supervise deadline with watchdog
  O-->>A: Exact commit, logs, metrics and artifacts
  A-->>S: Outcome and provenance
  S->>V: Hypothesis, baseline and evidence
  V-->>S: Reproduce or challenge the result
```

## Native host execution

accepted

The current host and coordinator spawn, message and schedule native specialists. The Python ledger enforces task ownership, dependency readiness, bounded revisions, exact-submission review and acceptance evidence.

Native children remain inspectable in the active conversation. Durable run state survives questions and context changes. The ledger records host identities and outcomes; the coordinator uses the host tools to carry out the workflow.

- The explicit app-server controller in runner.py uses its own dependency scheduler for unattended runs.

## Selective parallelism

accepted

Use one owner for coupled writes. Suggest eligible native tasks by remaining dependency depth and available author and host slots. The coordinator can choose any ready task. The unattended scheduler refills in plan order as prerequisites succeed.

Dependency depth is a proxy for urgency. Local simulations include regressions when long independent work starts late. The pilot on a small coding fixture gave both approaches 58/58 with higher elapsed time for the forced team. Retain four author slots by default and evaluate larger teams on wide workloads.

- Waiting for every task in a batch would delay dependents of faster tasks. Dispatch them as soon as their own prerequisites integrate.
- A direct LangGraph mapping can add step barriers. Keep optional workflow experiments outside the controller until they demonstrate a benefit on accepted tasks.

## Recover reviewed repair results

accepted

Before a repair commit is integrated, save the exact reviewed packet. Publish its receipt and current dependency handoff together. On restart, look for the matching Git marker before refreshing inputs.

An interruption between the Git change and the SQLite update can otherwise repeat an integrated repair after an intermediate read changes. A pending candidate with different input evidence must be reconsidered.


## Optional specialist engines

accepted

Use pinned headless OpenResearch for local experiment infrastructure and Pele for local static architecture views. Native agents own reasoning and acceptance.

Research needs reproducible experiments and service plans need diagrams the user can inspect, without starting another UI or replacing native task tracking.


## Bounded local research execution

accepted

Build the pinned OpenResearch backend with agent-related startup paths disabled; execute recorded commands with a deadline watchdog and preserve code provenance.

The upstream no-agent flag alone still schedules agent setup and updates. The patched engine passed an actual local experiment and lifecycle checks; arbitrary training commands still run with the caller&#x27;s permissions.

- The official CLI remains available for literature without building an engine.
- Remote compute requires a concrete project resource grant.

## Shared roles with focused workflows

accepted

Reuse the designer, builder and reviewer roles through the design-quality workflow, and use a bounded consultation for consequential competing proposals.

Web verification can use a project-owned Playwright driver to attach state reports and screenshots for independent inspection. The workflow records the design contract, relevant rendered states, real journeys, exact-revision evidence and repair ownership. A consultation exchanges independent proposals and one challenge round before recording the criteria, decision, strongest dissent and next check. Distinct tasks receive concrete scopes; recurring remits can use project custom roles.

- Create a project role when repeated work needs a distinct instruction set, tool surface or model choice.

## Domain methods without a second orchestration engine

accepted

Keep nine native roles and select from 19 portable skills. Canonical discovery installs each entrypoint and nested resource tree into Codex and Claude project layouts, and exports the same files in an archive. The coordinator attaches selected skill paths and acceptance to scoped worker handoffs.

Domain-specific data, runtime and evidence contracts differ across web/mobile/backend, ML, product, finance and HFT work. Conditional references preserve context and existing tool choices. Optional frameworks are recipes rather than mandatory dependencies. Content/portability validation and a small reasoning pilot do not establish universal performance superiority.

- Bulk-import provider marketplaces or spawn one persona per discipline.
- Load every domain into every prompt or run a second agent engine.

## Model selection by assignment

accepted

The optional split profile sets fixed tiers. Adaptive routing uses task purpose, complexity and attempts for the worker and reviewer, reserving a separate deep audit. Native coordinators request assignments from the host. The unattended controller sends model and effort with each turn.

An investigator can do routine log processing, implementation or research. Explicit task purpose takes precedence over the controller&#x27;s default specialist tier. Native runs preserve configured routes separately from reported model use. Controller traces distinguish requested settings from service reroutes.


## Source references

- codex_team/cli.py
- codex_team/native.py
- codex_team/state.py
- codex_team/git.py
- codex_team/verify.py
- codex_team/evaluation.py
- codex_team/native_install.py
- codex_team/research.py
- codex_team/architecture.py
- codex_team/resources/pele-render.mjs
- codex_team/resources/native_roles.toml
- codex_team/runner.py
- codex_team/routing.py
- docs/ADAPTIVE.md
- codex_team/contracts.py
- codex_team/scheduler.py
- codex_team/resources/design-quality.SKILL.md
- codex_team/resources/frontend-engineering.SKILL.md
- codex_team/resources/project-verification.SKILL.md
- codex_team/resources/design-quality/references/web-interface-review.md
- codex_team/resources/design-quality/references/interface-systems.md
- codex_team/resources/frontend-engineering/references/react-performance.md
- codex_team/resources/project-verification/references/browser-journey.md
- codex_team/resources/project-verification/scripts/web-state.mjs
- docs/WEB-QUALITY.md
- codex_team/resources/product-team.SKILL.md
- codex_team/resources/product-team/references/consultation.md
- docs/SPECIALISTS.md
- codex_team/capabilities.py
- codex_team/selection.py
- codex_team/resources/management-accounting/scripts/accounting.py
- codex_team/resources/financial-analysis/scripts/capacity_forecast.py
- codex_team/install.py
- codex_team/resources/capabilities.toml
- codex_team/resources/product-team/references/capabilities.md
- docs/CAPABILITIES.md
- codex_team/settings.py
- codex_team/resources/defaults.toml
- codex_team/codex.py
- codex_team/resources/product-team/references/native.md
- codex_team/resources/dashboard.html
- docs/ORCHESTRATION.md
