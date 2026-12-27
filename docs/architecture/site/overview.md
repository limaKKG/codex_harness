# Codex Team architecture

implemented

The native host manages subagents. A separate Codex controller can execute an unattended plan, a supplied batch or successive waves of work proposed by product managers. Both workflows use task-weighted scheduling by default and keep model requests, reviewed Git changes and acceptance evidence in local state.

## Team, evidence and optional engines

New Codex and Antigravity runs resolve model tiers from the selected provider by default. Claude Code uses its host settings. Native agents use the active host’s delegation and slot limits. The unattended Codex controller schedules work and verification within its configured budgets.

```mermaid
flowchart TB
  U[Codex, Claude Code or Antigravity] --> C[Native coordinator]
  C --> K[Discovered capability catalog]
  K -.-> E[Offline routing cases]
  K --> S[Per-task skill selection and overrides]
  S --> L
  S --> J
  S --> T[Scoped native specialists]
  C --> T
  A[Codex model list or Antigravity inventory] --> M[Model selection by assignment]
  M --> C
  M --> J[Unattended Codex controller]
  U --> B[Brief or validated batch]
  B --> J
  J --> F[Weighted scheduling or fixed override]
  C --> F
  F --> W
  J --> Q[Criterion checks on Git snapshots]
  Q --> V
  C <--> L[(Local task and evidence ledger)]
  L -.-> H[Local timing report]
  T --> W[Isolated implementation and review]
  W --> V[Runtime checks and fresh audit]
  V --> D[Reviewed local delivery]
  T -.-> O[OpenResearch: local experiments]
  T -.-> P[Pele: architecture documents]
```

## A change from task to accepted delivery

A claim acquires any named resources and verified inputs. With a fixed ceiling the author slot opens at submission. Automatic scheduling holds the task weight through review. Integration releases reservations and unlocks dependents.

```mermaid
sequenceDiagram
  participant C as Native coordinator
  participant B as Builder
  participant R as Independent reviewer
  participant L as Local ledger
  participant A as Fresh final auditor
  C->>L: Plan paths, dependencies and shared resources
  L-->>C: Ready tasks and review headroom
  C->>L: Claim task for a native worker
  L-->>C: Isolated cwd and verified input metadata
  C->>B: Send the scoped claim and inputs
  loop Until review passes or revision budget ends
    B->>L: Seal candidate and named Git artifacts
    L-->>R: Exact commit and submission token
    R->>L: Optional review start for the token
    R->>L: Independent verdict and criterion evidence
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

A completed failure directs the repair to the responsible owners. An unavailable check blocks delivery until it can run. Resume preserves completed evidence and recovers a pending merge only when Git confirms the expected candidate.

```mermaid
flowchart TB
  C{Independent QA on this commit} -->|Completed failure| F[Rejected delivery]
  C -->|Unavailable after permitted attempts| B[Stop and inspect logs]
  B --> U[Repair environment and request QA retry]
  U --> A[Reopen unavailable checks only]
  A --> C
  F --> P[Select repair owners]
  P --> Q[Preserve dependency order]
  Q --> R[Refresh required read results]
  R --> W[Build and review ready repairs in parallel]
  W --> I[Record integration intent]
  I --> G[Integrate under lock]
  G --> D[Publish repair receipt and current handoff]
  D --> H{More owners?}
  H -->|Yes| R
  H -->|No| T[Refresh affected reads on final revision]
  T --> V[Replay frozen checks on new revision]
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

## Selecting and evaluating a harness revision

Select a change on development traces and freeze it before independent evaluation. Every Codex Team release requires separate paired coding evidence on the exact release revisions. Packaging leaves tags and branches unchanged.

```mermaid
flowchart TB
  B[Initial commit] --> C[Current revision]
  C --> T[Inspect development traces]
  T --> P[Propose a scoped change]
  P --> G[Benchmark current and proposed commits]
  D[Fixed external development cases] --> G
  G --> R{Gate passes and reviewer accepts?}
  R -->|Yes| A[Adopt proposed revision]
  R -->|No| K[Keep current revision]
  A --> S{Stop?}
  K --> S
  S -->|Continue| C
  S -->|Stop| F[Freeze finalist]
  F --> V[Independent comparison]
  B --> V
  H[External held-out cases] --> V
  V --> E[Paired results for delivery review]
  E --> X[Check exact release pair and task evidence]
  X --> Y{No lost checks or solves?}
  Y -->|No| N[Stop and retain results]
  Y -->|Yes| Z[Verify clean HEAD and latest reachable tag]
  Z --> W[Package committed tree and record checksum]
```

## SOTA product teams

Each area manager reassesses the integrated product. A saved graph preserves work across pauses. Open findings return to planning or repair within the run budget.

```mermaid
flowchart TB
  G[Goal and acceptance criteria] --> D[Director assigns product areas]
  D --> M[Area managers prioritize their backlogs]
  M -->|New work| C[Director coordinates interfaces and dependencies]
  C --> L[(Saved task graph and messages)]
  L --> S[Scoped specialists and independent review]
  S --> I[Integrate accepted changes]
  I --> M
  M -->|All areas satisfied| A[Independent goal review]
  A -->|Gaps| M
  A -->|Pass| Q[Configured checks and optional maximum QA]
  Q --> V[Audit candidate and confirm delivery]
  V -->|Repair| R[Scoped fix and review]
  R --> Q
  V -->|Pass| B[Reviewed delivery branch]
  B -->|Authorized with executable evidence| P[Configured release commands]
```

## Native host execution

accepted

The current host and coordinator spawn, message and schedule native specialists. The Python ledger enforces task ownership, dependency readiness, bounded revisions, exact-submission review and acceptance evidence.

Native children remain inspectable in the active conversation. Durable run state survives questions and context changes. The ledger records host identities and outcomes; the coordinator uses the host tools to carry out the workflow.

- The explicit app-server controller in runner.py uses its own dependency scheduler for unattended runs.

## Selective parallelism

accepted

Keep one owner for coupled writes. Suggest tasks by downstream depth, free slots and declared resources. By default SOTA uses 48 scheduling units. Other runs use four units in standard quality and eight in maximum quality. Writers, investigation and complex work use more capacity. The native ledger holds that reservation through integration to allow revisions. The unattended scheduler refills in plan order as prerequisites succeed.

Dependency depth is a proxy for urgency. Local simulations include regressions when long independent work starts late. The pilot on a small coding fixture gave both approaches 58/58 with higher elapsed time for the forced team. Evaluate higher ceilings on workloads with enough independent tasks.

- Waiting for every task in a batch would delay dependents of faster tasks. Dispatch them as soon as their own prerequisites integrate.
- A direct LangGraph mapping can add step barriers. Keep optional workflow experiments outside the controller until they demonstrate a benefit on accepted tasks.

## Explicit large batches

accepted

Allow 1–100 slots while keeping task and turn budgets independent. Pin a supplied graph and check its minimum budget again on resume. Run Git preparation, sealing and integration outside the protocol reader loop under a shared lock. The integration worker opens its own SQLite connection to the same merge journal. On restart, confirm the reviewed replacement commit in Git before reusing a conflict resolution.

A known assignment list can launch without routing or lead turns. Serialized Git work preserves recovery and avoids delaying simultaneous model responses. Each host and provider still controls its actual capacity.


## Reviewed inputs and observable outcomes

accepted

Fingerprint declared Git blobs on submission. Recheck them at each dependent claim base. Preserve explicit criterion observations in native reviews. Require executable coverage for every writer criterion in unattended maximum quality mode. On resume, keep the skill assignment of an unchanged task so the unattended controller can recognize its frozen QA plan.

A consumer can identify a stale contract while receiving only metadata. A probe that covers one behavior leaves other requirements open until tested. The independent audit checks the assertions themselves.

- Copying complete workspaces into handoffs would expose unrelated data and bypass the checked base.
- Task-level coverage alone could miss a second acceptance item.

## Resume independent QA from saved evidence

accepted

Bind each probe to the plan identity, lane, phase, Git commit and full check. Reserve an attempt in SQLite before launching the sandbox. Validate saved evidence and reuse completed outcomes. Allow at most two automatic launches. Record an explicit retry request before reopening unavailable checks.

A restart can repeat an expensive failure or lose a launch in progress. A new commit needs fresh evidence. An operator can repair a broken environment without discarding completed results.


## Separate development from final evaluation

accepted

Use the optional improvement gate to select deterministic changes. Require paired development and held-out coding attempts for every Codex Team release. Check each behavior and fully solved attempts for losses. Keep normal delivery checks and independent review.

A pass on familiar examples can hide new failures. The coordinator controls access to the withheld cases and the revision budget. A JSON comparison alone cannot guarantee either.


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

Keep nine native roles and select from 21 portable skills. Canonical discovery installs each entrypoint and nested resource tree into Codex, Claude and Antigravity project layouts, and exports the same files in an archive. The coordinator attaches selected skill paths and acceptance to scoped worker handoffs.

Domain-specific data, runtime and evidence contracts differ across web/mobile/backend, ML, product, finance and HFT work. Conditional references preserve context and existing tool choices. Optional frameworks are recipes rather than mandatory dependencies. Content/portability validation and a small reasoning pilot do not establish universal performance superiority.

- Bulk-import provider marketplaces or spawn one persona per discipline.
- Load every domain into every prompt or run a second agent engine.

## Measure specific UI elements in the project browser

accepted

The design-md helper samples named elements on a prepared Playwright page. The stitch-ui comparison imports this sibling helper and checks computed styles and geometry against the same roles on the implementation. The caller owns navigation, trusted fixtures, controls and evidence storage.

A large secondary button can displace the intended action in an automatic summary. Named selectors make the choice explicit. A sampled match still requires independent visual and interaction checks.


## Model selection by assignment

accepted

Resolve the current Codex or Antigravity catalog once per new run by default. Preserve explicit project profiles, native host selection and saved runs. Purpose, complexity and prior attempts select worker and review tiers. The Codex controller validates saved routes before continuing. Native model reports stay separate from the requested settings.

An investigator can do routine log processing, implementation or research. Explicit task purpose takes precedence over the controller&#x27;s default specialist tier. Native runs preserve configured routes separately from reported model use. Controller traces distinguish requested settings from service reroutes.


## Antigravity session and subagent boundaries

accepted

The installed subagent roles use inherit, flash or pro. An explicitly launched interactive CLI session can request an exact listed ID for a coordinator, active owner or independent reviewer. Recheck availability before launch and lock the assignment while the process runs.

The CLI accepts model IDs for a session. Antigravity manages model selection for its native children. A separate session lock keeps the ledger available for other work and prevents two launches in the same assignment directory.


## Goal-driven product teams

accepted

Keep continuing product managers and their backlogs in a separate, explicitly requested Codex run. Save each wave before scheduling and reuse the existing task reviews, worktrees, checks and release receipts.

New work can depend on discoveries in an earlier round. A fixed batch cannot express these discoveries in advance. A cumulative graph lets the controller preserve ownership, completed work and verification across pauses. Independent review can identify missing work after managers report completion.


## Source references

- codex_team/cli.py
- codex_team/native.py
- codex_team/briefing.py
- codex_team/state.py
- codex_team/git.py
- codex_team/verify.py
- codex_team/evaluation.py
- codex_team/release_check.py
- codex_team/native_install.py
- codex_team/research.py
- codex_team/architecture.py
- codex_team/resources/pele-render.mjs
- codex_team/resources/native_roles.toml
- codex_team/runner.py
- codex_team/mission.py
- codex_team/batch.py
- codex_team/routing.py
- codex_team/catalog.py
- codex_team/antigravity.py
- docs/ADAPTIVE.md
- codex_team/contracts.py
- codex_team/scheduler.py
- codex_team/resources/design-quality.SKILL.md
- codex_team/resources/design-md.SKILL.md
- codex_team/resources/design-md/scripts/measure.mjs
- codex_team/resources/stitch-ui.SKILL.md
- codex_team/resources/stitch-ui/scripts/compare.mjs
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
- codex_team/metrics.py
- codex_team/handoffs.py
- codex_team/quality.py
- codex_team/verification.py
- codex_team/probes.py
- codex_team/resources/product-team/references/controller.md
- codex_team/resources/product-team/references/verification.md
- docs/IMPROVEMENT.md
- docs/RELEASE.md
- docs/experiments
- docs/SOTA.md
