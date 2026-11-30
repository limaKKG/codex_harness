# Research and architecture integrations

The native team can use OpenResearch for literature and local experiment infrastructure, and Pele for maintained service architecture views. The scientist, architect and verifier remain native Codex or Claude children in the active conversation. Their assignments, questions, evidence and acceptance stay in the same team ledger.

Below, `team` means `./.codex-team/bin/team` from the project root after installation. Upgrade the installation to receive the `research-lab` and `architecture-docs` skills and the ninth native role, `team_scientist` in Codex or `team-scientist` in Claude. Select the host’s actual native role where supported, or provide its role instructions to a named child.

## Literature and experiments with OpenResearch

Invoke `$research-lab` in Codex or `/research-lab` in Claude when the task needs literature-grounded hypotheses, ML training or reproducible experiments. The skill asks the scientist to define the hypothesis, baseline, data split, metrics, seeds, runtime/compute budget and stop condition. Existing project environments and experiment entry points supply the actual computation.

```bash
team research setup
team research doctor
team research search "robust evaluation of small language model classifiers" --limit 5
team research paper PAPER_ID --full
```

Plain setup installs the checksummed official OpenResearch `v0.2.30` CLI for literature access. The adapter’s local engine uses a separately built, pinned source version. Start it after engine setup:

```bash
team research setup --engine
team research start --revision HEAD --name "Classifier study"
team research status
```

Engine setup fetches commit `b74275826e1a5e2fb2c65cc6497d5683a1f07818`, applies the adapter’s guarded startup patch and builds with Cargo’s locked dependency graph. It provides a minimal embedded index for the headless service. The full OpenResearch UI build is outside this path. The build needs the upstream Rust toolchain and downloads its dependencies. The pinned package and source use the MIT license. [Source](https://github.com/alphaXiv/OpenResearch/tree/b74275826e1a5e2fb2c65cc6497d5683a1f07818), [Release](https://github.com/alphaXiv/OpenResearch/releases/tag/v0.2.30)

The guard patch is necessary because the pinned upstream `orx up --no-agent` treats that flag as a compatibility no-op and still schedules agent-related startup work. Under this flag the patch gates chat resumption and leases, agent preflight and updates, model/search refresh, demo and notice work, authentication monitors, background update/restart/telemetry paths, harness reapers and the engine watcher. The experiment runtime and run monitoring remain active. The adapter requires a digest-validated build receipt before starting. The broader upstream API remains present, so the wrapper’s local experiment path and native team’s authorization define the execution contract. [Pinned startup implementation](https://github.com/alphaXiv/OpenResearch/blob/b74275826e1a5e2fb2c65cc6497d5683a1f07818/src/commands/up.rs)

The wrapper isolates `ORX_DATA_DIR` and XDG settings, disables telemetry, sets project GitHub synchronization to false and uses a null starter model. The existing `HOME` and `CODEX_HOME` stay in use. A native scientist supplies the experiment command and reviews results. Local execution is the default, and remote training or paid compute needs an explicit resource grant from the operator.

For a project with an existing `scripts/train.py`, the local sequence is:

```bash
team research experiment --title "Fixed-seed baseline" --agent HOST_ID -- python3 scripts/train.py --seed 1
team research execute --experiment EXPERIMENT_ID --timeout 600 --wait
team research results --run RUN_ID
```

Copy the identifiers and `cwd` returned by each command. Each experiment owns a Git worktree on its recorded branch. For a candidate, create a child with `--parent BASELINE_EXPERIMENT_ID`, edit the experimental source in its returned `cwd`, then stage the intended paths and commit there. Invoke `research execute` from the original project. Execution requires a clean experiment worktree on the exact recorded branch and binds the run’s commit and source archive digest. Dirty edits are rejected. Keep normal product-task changes in their assigned team worktrees.

The command is fixed when the experiment is created, so a changed command belongs to a new experiment. `--agent HOST_ID` records the native scientist’s identity in experiment and run receipts. `research cancel --run RUN_ID --reason TEXT` cancels a run. Use `research stop` after experiments finish, or `research stop --cancel-active` to include active jobs in shutdown. Keep experiment IDs, exact code/data provenance, environment, metrics, failures and artifacts in the native task’s handoff, for example through `team work note`. Preserve literature claims with `team sources add`.

The pinned source build and real macOS experiment smoke runs passed. Run `362f4d21-82ac-4010-a264-e57f809bcc67` finished with exit 0, reported `loss = 0.25` and retained `metrics.json` from commit `68008c4c2c02e58016e82863eecadc8ef0b43711`, source archive digest `c0d6dd18716f0a9089114caaa9dc4f70a2f90423d4da443ab0f12259e303dd04`. An edited and committed child produced `loss = 0.5` at commit `a85805eebebb4f38eea122da3fff470726c029b8`, digest `7012bd344f7bcf887c6c889cea0ba1064606ecb265e5393dcb061039ddce5d75`. Its dirty source was rejected before that commit.

Separate cases covered command failure, deadline cancellation, explicit cancellation and a new CLI process attaching to the same engine PID. More than 300 KB of output retained its final `loss = 0.125` metric in the bounded log tail. Injected watchdog-spawn and initial receipt-write failures cancelled their real backend jobs. Stop and restart retained all eight experiments and runs and restored an earlier result. The final stop passed and left the engine stopped.

A 68.563-second observation, ending at engine age 128.933 seconds, recorded zero chat sessions, no sampled agent descendants and unchanged hashes for installed Codex, Claude and OpenCode executables plus the inspected Codex/Claude settings. Local receipts are in the fixture’s `.codex-team/research/smoke-*.json` files, with its path recorded in `/tmp/codex-research-smoke-location`. The build receipt is `.codex-team/tools/openresearch/engine.json` and includes source, patch-policy, patch and binary hashes. `/tmp/codex-openresearch-verification.json` records those hashes, the smoke receipts and the final fresh-install/runtime checks. Runtime was exercised on macOS arm64; the other platform binaries were not executed. These measurements establish the observed adapter behavior. Experiments execute trusted project commands with the caller’s permissions, and scientific validity still requires the native researcher and independent review. [Verification record](VERIFICATION.md)

## Maintained service architecture with Pele

Invoke `$architecture-docs` in Codex or `/architecture-docs` in Claude when creating a service or changing its boundaries. The architect reads the current implementation, produces a visible proposed plan and records consequential decisions before handing contracts to parallel builders. The same editable model then tracks the implemented service.

```bash
team architecture setup
team architecture init
team architecture render --theme light
team architecture check
```

Use `init` when the project lacks an architecture model. The default editable file is `docs/architecture/architecture.json`. It contains the service name, `proposed`, `implemented` or `mixed` status, summary, source paths, Mermaid diagrams and decisions with rationale and alternatives. Start with context, service/store boundaries and a critical sequence. Add deployment and recovery or a training/serving pipeline when the task needs them.

Setup installs MIT-licensed Pele `1.13.0` under `.codex-team/tools/pele` using npm with an exact version and `--ignore-scripts`. Node.js 20 or newer is required. The adapter verifies the pinned package integrity, installed contents, lockfile and renderer script. Rendering uses Pele locally through its synchronous SVG API. [Pele API](https://pele.run/api), [Pinned package](https://www.npmjs.com/package/pele/v/1.13.0)

Open `docs/architecture/site/index.html` for the generated view. `overview.md` retains a readable decision record and Mermaid source. `manifest.json` binds the model, selected implementation files, renderer and generated files by hashes. `--spec` and `--output` select other paths within the repository.

Maintain the model after interface, ownership, storage, deployment or failure behavior changes. Run `architecture check`, inspect changed sources and compare the diagram with the implementation, update the model and decisions, then render and review again. A changed source hash identifies documentation that needs attention. Semantic correctness still needs source inspection and an independent review of the rendered view.

The wrapper disables diagram links and images and validates static SVG output before embedding it. This applies Pele’s documented distinction between text escaping and host responsibilities for external resources, supplied markup and error display. The generated local documents use the wrapper’s fixed rendering options. [Pele security](https://pele.run/security)

These integrations adapt selected upstream capabilities through versioned local wrappers. Their reproducibility depends on the recorded source/runtime versions, project commands, evidence and the scientific or architectural assumptions being reviewed.
