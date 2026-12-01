# Codex Team architecture

implemented

The active Codex or Claude conversation selects domain skills and schedules native specialists. A discovered capability catalog packages original methods and conditional references for both hosts. The local Python ledger preserves scoped assignments, immutable candidates, independent reviews, required checks and bounded repairs. Optional research and diagram engines support specialist work.

## Team, evidence and optional engines

The host chooses domain guidance and schedules the existing native roles. Catalog discovery packages skill files; it performs no inference. The ledger enforces delivery and evidence. Optional tools are adopted for specific project needs.

```mermaid
flowchart TB
  U[Operator in Codex or Claude] --> C[Native coordinator]
  C --> K[Discovered capability catalog]
  K --> S[Selected skill and conditional references]
  S --> T[Scoped native specialists]
  C --> T
  C <--> L[(Local task and evidence ledger)]
  T --> W[Isolated implementation and review]
  W --> V[Runtime checks and fresh audit]
  V --> D[Reviewed local delivery]
  T -.-> O[OpenResearch: local experiments]
  T -.-> P[Pele: architecture documents]
```

## A change from task to accepted delivery

The host coordinates independent workers. The ledger seals each revision and accepts its review by token and commit. Failed reviews, required checks or final audit findings return to a scoped owner within the same run and configured budget.

```mermaid
sequenceDiagram
  participant C as Native coordinator
  participant B as Builder
  participant R as Independent reviewer
  participant L as Local ledger
  participant A as Fresh final auditor
  C->>L: Plan owned paths and dependencies
  C->>B: Spawn task with isolated workspace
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

Keep tightly coupled changes with one builder and split independent work or distinct verification hypotheses.

On one controlled small fixture, both the focused and forced four-worker approaches reached 58/58; the forced run took about three times longer. These completion and timing observations are bounded to that fixture. Broader quality conclusions require repeated comparisons on representative product tasks.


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

The workflow records the design contract, relevant rendered states, real journeys, exact-revision evidence and repair ownership. A consultation exchanges independent proposals and one challenge round before recording the criteria, decision, strongest dissent and next check. Distinct tasks receive concrete scopes; recurring remits can use project custom roles.

- Create a project role when repeated work needs a distinct instruction set, tool surface or model choice.

## Domain methods without a second orchestration engine

accepted

Keep nine native roles and select from 17 portable skills. Canonical discovery installs each entrypoint and nested resource tree into Codex and Claude project layouts, and exports the same files in an archive. The coordinator attaches selected skill paths and acceptance to scoped worker handoffs.

Domain-specific data, runtime and evidence contracts differ across web/mobile/backend, ML, product, finance and HFT work. Conditional references preserve context and existing tool choices. Optional frameworks are recipes rather than mandatory dependencies. Content/portability validation and a small reasoning pilot do not establish universal performance superiority.

- Bulk-import provider marketplaces or spawn one persona per discipline.
- Add a keyword router or nested agent engine; neither is needed for native host selection.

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
- codex_team/contracts.py
- codex_team/scheduler.py
- codex_team/resources/design-quality.SKILL.md
- codex_team/resources/product-team.SKILL.md
- codex_team/resources/product-team/references/consultation.md
- docs/SPECIALISTS.md
- codex_team/capabilities.py
- codex_team/install.py
- codex_team/resources/capabilities.toml
- codex_team/resources/product-team/references/capabilities.md
- docs/CAPABILITIES.md
