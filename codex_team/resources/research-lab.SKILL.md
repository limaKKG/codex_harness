---
name: research-lab
description: Coordinate literature-grounded ML research, model training and reproducible experiments with a native scientist agent and an optional headless OpenResearch engine. Use only when the task needs scientific investigation or experiments.
---

# Research lab

Keep the current Codex or Claude conversation as coordinator and delegate a bounded question to the native scientist role. Use the project's research-engine adapter when available. OpenResearch supplies experiment infrastructure; the native agent remains visible in the host and the main team ledger owns the assignment, review and acceptance.

Define the research question, falsifiable hypothesis, target metric, baseline, dataset and split, seed policy, runtime/compute limits and stop condition before training. Check data rights, leakage and whether the proposed comparison can answer the question. Ground material choices in primary papers and implementation sources, and preserve those sources with the team's research packet command.

Inspect the installed headless engine and its supported commands before creating a project or experiment. Use local compute by default. Prefer existing project environments and entry points. Do not start a nested agent session, a dashboard, paid compute, or a remote training job merely to perform local bookkeeping. Remote resources follow the operator's concrete authorization and budget.

Use the installed `./.codex-team/bin/team` from the original project as `team` below. `team research doctor` reports optional capabilities. `team research setup` installs literature support; `team research setup --engine` builds the pinned, patched backend without its UI. Run setup only when the task needs that capability. Keep the returned tool and data locations local.

Start with `team research search 'the bounded research question' --limit 10` and inspect relevant papers with `team research paper PAPER_ID --full`. Preserve the sources, access limits and claims through `team sources add RUN --file SOURCE_PACKET.json`. Search results are leads, not evidence that the full papers were read.

For experiments, commit the intended input code and use `team research start --revision COMMIT`. It registers an isolated research workspace. Inspect `team research status` before resuming; keep the existing project and its recorded base explicit. Create a bounded experiment with `team research experiment --title 'Hypothesis and comparison' --agent HOST_ID -- python3 train.py --seed 42`. Use `--parent EXPERIMENT_ID` for a related variant. Record the returned project, experiment and workspace identifiers in `team work note RUN --agent HOST_ID --text '...'`.

Make experiment-specific changes in the returned `cwd`, which is the experiment's own Git worktree. Commit those changes before execution. The engine archives the experiment branch's committed revision; dirty or untracked work must be resolved before starting. Keep the baseline branch intact, and use a child experiment to compare a changed method or command. Large datasets and environments outside Git need their own version or content digest and explicit paths in the experiment record.

Execute the saved command with `team research execute --experiment EXPERIMENT_ID --timeout 600 --wait`. For longer work omit `--wait` and continue independent tasks, then inspect `team research results --run EXPERIMENT_RUN_ID`. The local watchdog enforces the recorded deadline. A failed or cancelled run is evidence of that outcome, not completion. The returned metrics are limited to the documented log tail; inspect full logs and artifacts when needed. Use `team research cancel --run EXPERIMENT_RUN_ID` to stop a run and `team research stop` to stop an idle engine. `stop --cancel-active` explicitly cancels its active runs first and preserves the recorded data.

Record exact code revision or working-tree fingerprint, environment, hyperparameters, dataset identity, seeds, checkpoint and artifact locations, metrics and failures. Tie engine project and experiment identifiers back to the same native task. A process starting is not a successful experiment, and a better training metric alone does not prove a better held-out model.

Run a cheap discriminating pilot before scaling. Compare a fixed baseline with the candidate, isolate one material change when possible, and report uncertainty across seeds where variation matters. Preserve failed experiments so the next worker does not repeat them. Let an independent verifier reproduce the metric from the recorded artifacts and inspect evaluation leakage and resource use.

Return a concise research handoff: hypothesis, source-backed rationale, executed experiments, measured result, limitations, artifact references and the next justified experiment. Update the project's architecture and experiment flow when model serving or training boundaries change. Escalate material tradeoffs to the coordinator while independent work continues.
