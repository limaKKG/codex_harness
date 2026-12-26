# How to compare harness changes

Start with one recurring failure in a task trace. Can we fix it without breaking work the harness already handles? A development comparison helps choose a revision. A separate set of unseen tasks tells us how far the change transfers.

This workflow adapts [RSIBench, Appendix B](https://arxiv.org/html/2612.41450v1#A2) to local, executable checks. The paper compares revisions of the Pi harness with a fixed model. We use a stricter rule for deterministic tasks. Any case that loses passes blocks advancement. The coordinator proposes changes and decides when to stop. The benchmark runs commands on frozen Git commits. It never edits the harness or promotes a branch.

For every release of Codex Team, also follow the [release procedure](RELEASE.md). It requires fresh coding attempts on the exact candidate and separate evidence for development and held-out tasks. Deterministic replay remains useful when the behavior under development is directly executable.

## Replay the routing example

From a Git clone containing the 0.13.0 baseline and the new version, run the following commands at the repository root. The [adapter](experiments/routing_benchmark.py) combines the original 28 examples with [36 mixed instructions](experiments/skills-instructions.json). It emits one command per task. The driver invokes the selector from each checkout and checks the full set of returned skill names.

```bash
study=$(mktemp -d)
python3 docs/experiments/routing_benchmark.py > "$study/development.json"
./team benchmark --spec "$study/development.json" --gate improvement \
  --baseline 02840db --candidate HEAD --output "$study/round.json"
python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["improvement"])' "$study/round.json"
```

With 0.14.0 at HEAD, the comparison should show 18 improved cases, no losses and a gain of 28.125 percentage points. All these cases are public development examples. See the [independent evaluation](VERIFICATION.md#version-0140) for the separate final result.

## Use it on a new problem

1. **Freeze the comparison.** Pick the starting commit, editable paths, evaluator version, budgets, stop rule and required checks. Keep the evaluator outside the editable paths. Record the model and tool settings if they affect the result. Give an independent reviewer custody of a separate final set. Freeze digests before making changes and check for overlap in the actual inputs, including paraphrases. Never use final scores or prompts to choose between drafts.
2. **Capture failures.** Use an external [benchmark specification](../README.md#verify-the-real-product) with distinct tasks. Retain the output, including failed attempts. Inspect evidence from the current revision, identify a common cause and change one behavior. Check the diff scope and make sure the revision launches before timing or scoring it.
3. **Run a round.** Use the reviewed incumbent as `--baseline` and the proposed commit as `--candidate`. Run the same pinned launcher with `--gate improvement` and a fresh `--output` file each time. Check the two commit IDs, `integrity.execution_sha256`, repeats and timeout against the plan. The runner replays both sides on each invocation. Store reasons for rejections alongside accepted steps.
4. **Inherit or stop.** A passing round recommends `improvement.next_incumbent`. Have a reviewer challenge the result before adopting it. A failed gate keeps the earlier SHA. Use the accepted code and its new traces for the next proposal. Stop at the agreed limit or when the development cases are saturated.
5. **Measure transfer once.** Freeze the finalist. Have the reviewer compare the initial and final commits on the withheld set without the development gate. Report `100 × comparison.score_difference` in percentage points, paired gains and losses, and invalid runs separately. The ordinary command exits 1 if any candidate case fails, so read the report even on a nonzero exit. If a result warrants another change, retire the exposed set and freeze a new one. Keep normal delivery checks and the fresh audit.

## What the optional gate means

Each side runs the same cases and repeat count. A win means a higher pass count on one case. A case that improves in three repeats counts as one win.

| Observation | Result |
| --- | --- |
| More total passes, at least two distinct wins and no case loses passes | Exit 0 and recommend the candidate, even if some known failures remain. |
| A tie, one win, any per-case loss, identical commits or identical argument vectors under different IDs | Exit 1 and retain the baseline. |
| Missing command, timeout, signal, dirty worktree or ambiguous failure on either side | Exit 1. See `improvement.inconclusive`. Affected cases are excluded from win, loss and tie lists. `lift_pp` is null. |

A check passes when it completes with its declared exit code and no marker. For a confirmed behavioral miss, print `CODEX_TEAM_REGRESSION` on its own line and exit 1. Let setup, parsing and assertion-driver errors surface separately. Mutants measure check sensitivity and have no vote in this gate. The raw comparison still counts all failures. Without `--gate improvement`, the candidate must pass every case to exit 0.

Commands run with local permissions. Only run trusted drivers and commits. The runner hashes the specification and declared inputs. It cannot prove that two different commands test different tasks, enforce blindness, or freeze the network, interpreter or model. Repeating one artifact measures repeatability of scoring. To estimate agent quality or cost, run independent generations on matched tasks and keep failures in the denominator.

## Comparing verification and retries

Ask each worker to deliver a real code change and executable regression tests. Score the change with independent behavior checks. Run the tests on the worker’s code and an independent correct implementation, then on the original and a set of isolated faults. Credit only assertion failures when both positive controls pass. Keep setup errors, timeouts, import crashes and missing tests separate. Check whether each fault survives the public tests before using it.

If the worker handoff stays fixed, feed the same sealed code and tests to both verification engines. Reopen saved state between requests. Compare substantive verdicts first, then count actual launches and time spent in the probe. Include a changed commit and an interrupted launch in the development checks. Keep the final tasks separate. Report generation costs once and verification results by engine. This replay supplements the [paired release evaluation](RELEASE.md).
