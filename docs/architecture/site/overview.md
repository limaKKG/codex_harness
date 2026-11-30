# Codex Team architecture

implemented

Native agents perform the work. A local Python controller preserves scoped tasks, isolated Git candidates, independent review and verification. Optional headless research and diagram engines support specialist work without replacing the active conversation.

## Team, evidence and optional engines

Solid paths show the core delivery loop. The optional engines supply local experiments and static documentation; native agents retain responsibility for reasoning and review.

```mermaid
flowchart TB
  U[Operator in Codex or Claude] --> C[Native coordinator]
  C --> T[Scoped specialist team]
  C <--> L[(Local task and evidence ledger)]
  T --> W[Isolated implementation and review]
  W --> V[Runtime checks and fresh audit]
  V --> D[Reviewed local delivery]
  T -.-> O[OpenResearch: local experiments]
  T -.-> P[Pele: architecture documents]
```

## A change from task to accepted delivery

The user checkout remains separate while exact candidates and the integrated result are checked.

```mermaid
sequenceDiagram
  participant C as Coordinator
  participant B as Builder
  participant R as Reviewer
  participant L as Local ledger
  participant V as Verifier
  C->>L: Plan owned paths and dependencies
  C->>B: Native task and isolated workspace
  B->>L: Submit changes and evidence
  L-->>R: Sealed commit and submission token
  R->>L: Verdict for exact submission
  L->>L: Integrate accepted candidate
  L->>V: Fresh checked snapshot and receipts
  V->>L: Independent acceptance on exact head
  L-->>C: Local delivery branch and report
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

Use the active Codex or Claude host for interactive subagents and keep durable coordination in the local ledger.

The user can see actual children in the host while tasks survive questions and context changes.

- An external app-server controller remains available for explicitly unattended jobs.

## Selective parallelism

accepted

Keep tightly coupled changes with one builder and split independent work or distinct verification hypotheses.

The controlled small fixture reached 58/58 with either approach; the forced four-worker run took about three times longer.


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
