# Verification and evaluation

## Version 0.4 native workflow, 30 November 2026

The upgrade follows the primary sources and visual demonstrations in the [November research record](RESEARCH-2026-11.md). The controller remains standard-library Python. Validation ran on macOS with Python 3.14.2, desktop Codex CLI 0.171.0-alpha.13.2, PATH Codex CLI 0.154.0 and Claude Code 2.1.63. The final existing 29 offline tests passed in 20.652 seconds. Temporary checks exercised the new native lifecycle, host installers, research packets, context discovery, verification runner and benchmark evaluator without adding persistent test files.

### Live generation and independent acceptance

The existing `tests/live_quality.py prepare` fixture supplied the same four-file incident-triage brief and a public smoke check that already passed at baseline `809a31ff52220411192529cb0c7fac4b9d535679`. The native workflow used GPT-6.2 Sol with medium coordinator reasoning and explicitly requested that model for all children. Builders and reviewers used actual named host subagents, including the native role-prompt fallback because this host did not expose a custom role selector. Validation and ranking assignments overlapped; dependent JSONL and CLI work followed integration. Four task reviews and a fresh final audit were recorded under run `20261130-78856bffd6`.

The original fixture's Git metadata was read-only inside the Codex sandbox. The coordinator recovered by using an isolated clone and kept the original checkout unchanged. This initial recovery is included in the native wall time. The initial failed ledger is distinct from the completed run. The final audit reported 65 independently written CLI/API checks; the external scorer then evaluated the artifact independently. The evaluator was omitted from both task packets and both models were instructed not to read it; this is a workflow boundary rather than a claim of complete filesystem isolation.

| Workflow | Exact candidate | Held-out acceptance | Generation wall time |
| --- | --- | ---: | ---: |
| Starting implementation | `809a31ff52220411192529cb0c7fac4b9d535679` | 6/58 | — |
| Native team, four builders, four task reviews and final audit | `648db732ba4530bee7d206136c3cfea984c2cef7` | 58/58 | 458.39 s |
| Single GPT-6.2 Sol agent, medium reasoning | `130c36070845b8b3623d906786db776429b9d0f7` | 58/58 | 153.72 s |

Both generated candidates changed only the four owned implementation files. These are one generation run per workflow on one small task. The later repetitions replay acceptance cases against those frozen artifacts; they are not independent model generations. This comparison demonstrates delivered behavior and the cost of the forced four-task workflow, with no measured quality advantage on this fixture. It informed the default guidance to keep tightly coupled work with one builder, use fresh scoped context for independent leaves, and add parallel lanes for distinct work or verification risks. Those routing refinements need broader repeated comparisons before claiming an efficiency gain.

The native CLI's final `turn.completed` reported 2,908,716 input tokens, 2,807,040 cached input tokens and 14,579 output tokens. The single-agent CLI reported 153,916 input, 129,792 cached input and 6,691 output tokens. These are the exposed CLI counters, not billing measurements. The native JSONL did not separately expose child usage or native spawn events, so no complete per-child cost or peak live-turn count is asserted. The ledger stores supplied real host task IDs and recorded assignments; the host's subagent UI supplies live activity.

### Challenging the verifier

The external benchmark embedded its drivers and case data in hashed JSON argument arrays. Two repetitions across ten conditions executed 1,160 cases in 114.577 seconds of evaluator time. Baseline passed 12/116; candidate passed 116/116. Each of five seeded behavioral defects was detected in both repetitions:

| Mutant | Distinct failing cases per repetition |
| --- | ---: |
| Booleans accepted as integers | 1 |
| Duplicate JSON keys accepted | 1 |
| Score cap removed | 14 |
| ASCII tie ordering removed | 14 |
| Zero limit treated as default | 3 |

An unchanged candidate used as a control survived with 116/116 passes. Import and syntax controls returned an infrastructure exit without the regression marker and were ineligible for mutation detection. The raw report consequently contains five detections among six eligible conditions, plus two ineligible controls. The five intentionally faulty behavioral variants were all detected; the unchanged control must not be described as a missed defect.

An independent audit also reproduced an evaluator that rewrote its own external script after the baseline, creating a false improvement for identical commits. The fixed evaluator snapshots declared `inputs`, hashes their bytes, and verifies both originals and snapshots before and after each case. The reproducer now aborts without an accepted report. Undeclared absolute file operands and relative parent-path operands are rejected. Inline code is covered by the specification digest; undeclared imports, interpreter binaries and network data remain outside this integrity scope.

### Lifecycle and real-surface checks

Independent temporary checks reproduced and verified fixes for occupied readiness ports, stale ignored build outputs, concurrent question answers and unbounded resubmission. An unrelated listener now receives no request and stays running when verification rejects its occupied port. Fresh service readiness and a driver identity assertion pass. Checks execute in one fresh retained audit snapshot, share generated ignored outputs, and hash the tested runtime files. Changing an ignored file afterward blocks completion. Answering holds the run lock and clears questions in the same database transaction as the input; a later question remains pending. Identical submission retries preserve their token and revision, while changed submissions obey the revision limit.

The complete failed-check → scoped repair → independent review → integration → recheck → final audit cycle completed in the same run ID. Research → integration → `plan --extend` → implementation also completed without losing prior submissions or reviews. Duplicate task IDs, missing dependencies, unordered overlapping writers and task-budget overflow failed without changing the saved graph. Final acceptance rejects stale SHA/configuration, unresolved questions and dependent/author audit identities.

The live model run used the initial 0.4 native loop. These subsequent integrity fixes were exercised through the actual CLI in temporary fixtures, rather than represented as another model-generation run. The browser displayed the real completed run, all four native assignments, their models and independent reviewers, the accepted commit, and check state. Filtering by reviewer returned the matching review event; workspace details opened correctly. The browser reported no console errors on that journey.

Claude's `agents --setting-sources project` discovered all nine final installed project roles, including the scientist. Actual Claude inference returned “not logged in,” so Claude end-to-end model execution remains unverified on this machine. Installation and role discovery are separate from inference. Codex native execution and the existing unattended app-server mode are separate lifecycles; external app-server threads cannot be shown as native children of the current chat.

Fresh installation, repeated installation and upgrade passed separately for `--host codex`, `--host claude` and `--host both`. Each enabled host received nine roles and four synchronized skills; authored root guidance, custom roles and existing disabled-agent/concurrency settings remained intact. An independent extracted-archive check installed both hosts with only Python and Git on PATH, without Node, npm or Cargo. The archive contains the optional adapters and their source resources, while downloaded engines, caches and experiment data remain local. Local final installation evidence is in `/tmp/codex-team-v04-portable-final.json`.

Reproduce the artifact acceptance with `python3 tests/live_quality.py prepare`, complete its brief in the selected workflow, then run `python3 tests/live_quality.py score PROJECT --revision COMMIT`. Native workflow instructions are in the installed `product-team` skill. Use `team benchmark --spec EXTERNAL.json --baseline BASE --candidate CANDIDATE --repeat 2` for independent executable cases and mutant revisions. Keep fixed briefs, evaluators, model availability and limits, record generation failures, and use multiple representative projects before making comparative quality claims.

### Optional research and architecture engines

Pele 1.13.0 was installed from the exact npm package with its recorded SRI and lifecycle scripts disabled. Actual local rendering produced static SVG, a standalone HTML view and the Markdown overview. The harness architecture now includes system context, reviewed delivery and bounded local experiments. All three diagrams were inspected in the browser; the reviewed pages reported no console errors. An independent code review corrected ownership of worktree creation and deadline supervision in the research sequence.

Temporary adapter checks rejected malformed diagrams with diagnostics, duplicate IDs, oversized inputs, excessive edges, unsafe resources and changed runtime/output bytes. Rendering succeeded with network hooks made unavailable. A simulated late author edit to each generated file, including the manifest, was preserved instead of overwritten. Partial setup failure and retry were checked. Source fingerprints cover the CLI, native lifecycle, review/check modules, optional adapters and role definitions. The drift check establishes correspondence to these files; semantic correctness was assessed separately by source review.

OpenResearch v0.2.30 was built from commit `b74275826e1a5e2fb2c65cc6497d5683a1f07818` using its Rust 1.100.0 toolchain and locked dependencies. The adapter's no-agent patch has policy digest `74e0f4e1d9546185734454ae44f1ca271ee5e5d6ee28377eee1894e875154905`; the tested source diff has digest `7cae122611c7108475e4c71ef0b0597be89d4bf17596f7ee6f3e023fa0adece4`. This builds the backend and local host helper with a minimal embedded index rather than the frontend application. The official checksummed literature CLI returned a real alphaXiv search response.

A real local engine registered an isolated project with GitHub sync disabled and a null starter model. Experiment run `362f4d21-82ac-4010-a264-e57f809bcc67` completed with exit 0, emitted `loss = 0.25`, and retained `metrics.json`. The engine recorded commit `68008c4c2c02e58016e82863eecadc8ef0b43711` and source archive digest `c0d6dd18716f0a9089114caaa9dc4f70a2f90423d4da443ab0f12259e303dd04`. This tiny command validates execution, provenance and result retrieval; it is not a model-training quality benchmark. Separate real runs exercised a nonzero exit, deadline cancellation and explicit cancellation. A fresh CLI process authenticated and reattached to the same engine.

An idle observation lasted 68.563 seconds and ended at engine age 128.933 seconds, beyond the upstream delayed agent-update startup. Its samples found no agent descendant processes, the engine database contained zero chat sessions, and the inspected Codex, Claude and OpenCode executables and Codex/Claude settings retained their hashes. This is sampled evidence for the patched startup path, not an exhaustive proof of all upstream behavior. The wrapper does not expose remote compute or chat creation. Trusted experiment commands retain the caller's permissions.

A child experiment received its own Git worktree. Editing and committing it produced metric 0.5 at `a85805eebebb4f38eea122da3fff470726c029b8`, with a different source digest; executing dirty work was rejected. A log larger than 300 KB retained its final metric 0.125 in the bounded tail. Injected watchdog-spawn and initial-receipt-write failures both cancelled real jobs. Stop and restart preserved all eight experiments and runs and retrieved the earlier result, then final shutdown left no engine running.

Independent temporary failure checks also verified that an unavailable runs API prevents shutdown, wrong branch/commit or backend identity prevents acceptance, unreceipted CLI execution is refused, authored installation sidecars remain intact, and an interrupted source fetch resumes. A backend exit 0 cannot produce a successful waiting command after timeout or missing/failed supervision. Fresh official CLI installation, cached engine reuse and an idempotent setup rerun passed. These checks cover the implemented local adapter; GPU training, remote backends and scientific model quality were not evaluated.

The detailed local run receipts are the fixture's `.codex-team/research/smoke-*.json`, located through `/tmp/codex-research-smoke-location`. Pinned source, patch, helper, binary and license hashes remain in the local engine build receipt. Reproduction commands and optional runtime requirements are in [integrations](INTEGRATIONS.md).

## Version 0.3 project guidance

The test suite exercises starter guide creation, preservation of existing guides during installation, and managed-section sync with CRLF and Unicode author text. A paused run retains the same root text and digest when the original guide is edited before resume. The scoped test gives the worker and reviewer the applicable committed directory override while the director receives the root guide.

Live macOS run `20261111-2f16a69de6` used a repository with distinct labels in its committed root guide, uncommitted root override, committed component guide, and committed component override. The brief asked for the active labels without supplying their values. The director used the active root value in its acceptance criteria. The specialist wrote both active values into the requested file. The reviewer received both scoped guide digests. The accepted commit changed only `src/manifest.txt`, and the original checkout stayed at the starting commit.

## Version 0.2 quality gates

The regression suite exercises dependency-driven dispatch, failed and waiting branches, cancellation, immutable reviews, and recovery from a disconnected Codex server. An end-to-end test deliberately accepts a bad worker candidate in lead review. The controller corrects a weak baseline-green QA probe, rejects the candidate through the frozen regression, repairs its owning task, replays every probe on the new SHA, and audits the repaired commit. It also exercises snapshot mutation, release failures, and local installation upgrades.

The real probe sandbox was checked with the desktop and PATH Codex binaries on macOS. Each allowed writes to its private scratch directory, denied write access to the checkout and a sibling file, denied a connection to a running loopback listener, and removed a synthetic parent-process environment variable from the tested command.

### Reproduce the independent live fixture

```bash
python3 tests/live_quality.py prepare
```

The command creates a disposable Git repository and prints its exact run and scoring commands. The brief divides a Python JSONL incident triage CLI into four tasks across backend, ML, and platform. Backend validation unlocks the JSONL parser. The platform CLI waits for the parser and ranking contracts. The public smoke test is already green on the base.

The scorer executes 58 cases from outside the fixture against an exact archived Git commit. It covers strict types and ranges, duplicate keys and IDs, physical line numbers, atomic CLI errors, integer arithmetic, ties, limits and seeded random batches. It also checks that edits stay inside the four assigned files. With `--run-id` it adds task order, model turns, peak concurrency, and token usage from the trace.

On the live max-quality run `20261111-dc5cab75ca`, five Codex turns overlapped. Three independent QA agents froze 12 executable probes. Eleven reproduced a failure on the base commit, and the public smoke probe passed there. The platform lead returned the first CLI candidate for revision. The team made the correction and delivered commit `26b3361fc65559c756e3d0dcdb8c4371866c527d`. All 12 probes and the configured smoke check passed, the Astra audit accepted the exact commit, and the external scorer passed all 58 cases with zero edits outside the four files. The original fixture scored 6 of 58.

An additional replay using the final probe implementation reproduced all 24 baseline and candidate receipts from the frozen plan. The local dashboard displayed the 12/12 count and audit verdict from the live run. The live controller recorded 19 model turns and 1,905,276 total tokens, including 1,390,848 cached input tokens.

The same frozen QA probes detected five targeted mutations of the accepted tree. The variants accepted booleans as integers, accepted duplicate JSON keys, omitted the score cap, lost the ASCII tie-break, or treated a zero limit as the default. Each variant was tested on a separate disposable commit.

On the same fixture and brief, the standard mode's integrated commit `2e1cd1993a3f533e8c67317dabd3dba370e53c9b` also scored 58 of 58. This single fixture establishes stronger verification evidence in max mode and leaves comparative quality across projects open.

## Reproduce the local tests

```bash
./team doctor
python3 -m unittest discover -s tests -v
```

The offline suite runs the actual CLI against disposable Git repositories and a deterministic app-server protocol fixture. It checks:

- A blocking question, saved thread reuse, and two overlapping specialist turns.
- Explicit stream boundaries, independent review, and a rejected candidate returning to its worker.
- Peer messages, metadata traces, and the detailed trace controls.
- Parallel write conflict reconciliation and protection of the original checkout until apply.
- A council challenge followed by revised briefs, and a read-only plan.
- Design feedback, revision and approval in one run.
- An integrated check failure followed by scoped repair and a passing recheck. Successful and failed release commands are recorded without replay.
- Recovery after a disconnect and continuation from a turn limit without repeating a completed phase.
- Portable installation, fallback model selection, and invalid path and task graph rejection.

All 29 offline tests passed for version 0.3. The app-server fixture verifies controller behavior deterministically. Model judgment and generated code need separate live tests.

## Version 0.1 live macOS validation

The account exposed GPT-6 Luna, GPT-6.1 Sol, GPT-6.1 Terra, and GPT-6 Astra through the desktop Codex CLI 0.167.0-alpha.3.2. The PATH CLI 0.154.0 exposed a different catalog, and `team doctor` selected the configured fallbacks. Both binaries accepted the local named sandbox probe.

Run `20261111-b5b3361378` paused for an explicit casing choice. An answer from a new CLI invocation resumed the same director thread, then dispatched backend and ML concurrently to separate Git worktrees. The trace recorded an ML-to-backend lead message. Two Terra implementations passed separate Sol lead reviews, integrated as distinct commits, and passed the configured Python check. The original checkout stayed at its base. The controller recorded 379,738 total tokens, of which 245,376 were cached input. These are runtime counters.

Run `20261111-757297cb36` started from an installed copy in a second repository. It used Luna to route the explicit stream list, Sol for both lead challenges, Astra for adjudication, and Terra for implementation. The trace contained 13 turns, 58 detailed tool events and two peer messages. The integrated check passed inside the Codex sandbox. An explicit apply fast-forwarded the disposable checkout, where the combined test and a separate assertion for the chosen lowercase behavior passed again.

| Tiny fixture configuration | Acceptance | Runtime total tokens | Cached input tokens |
| --- | --- | ---: | ---: |
| Team with a forced council and independent reviews | Passed | 463,377 | 260,736 |
| Plain Codex exec using GPT-6.1 Sol | Passed | 160,300 | 139,264 |

This is one comparison on a deliberately small fixture. The team consumed about 2.9 times as many total tokens and produced two reviews, a decision record, separate Git commits and a trace. The comparison does not estimate billing or show a quality gain on the fixture.

The smoke fixture consisted of two independent modules. The backend implemented label normalization and the ML stream implemented an arithmetic mean with an empty-input case. The fixture exercises coordination, persistence, and integration. It does not measure performance on real product work, production deployment, or domain judgment.

The local dashboard was checked through its HTTP API and headless Chrome. The browser rendered the run status, token total, live connection state and peer-message events. Codex app-server listed the installed `product-team` skill as enabled in the destination repository.

## Evaluate on real work

Use reproducible fixtures and independent acceptance checks. Run comparable settings from the same Git commit, with the same tool access and fixed model availability. Record completion, failure reason, review findings, false acceptance, elapsed time, input tokens, cache hits, and output tokens. Use several repeated runs to characterize variation.

| Fixture | Acceptance | Comparison |
| --- | --- | --- |
| A narrow backend bug | A regression reproduces before the fix, passes afterward, and existing behavior stays intact | Plain Codex, one-stream team, and different review tiers |
| Backend + ML integration | API contract, offline baseline, leakage checks and a known fixture pass | Sequential team, parallel team, and dependency-aware team |
| A consequential system design | Written alternatives, failure modes, migration and rollback, scored by an independent reviewer | Direct architect and architect with council |
| Product and design discovery | Source quality, observable user needs, clear decisions, a reviewable design and a real feedback checkpoint | Single researcher and parallel product, growth and design streams |
| Interrupted execution | Completed work is preserved and re-verified after forced restart | App-server disconnect, process exit and human checkpoint |

A live smoke test demonstrates functioning orchestration. A state-of-the-art claim requires a broader comparison on the tasks this team will actually run. Production releases require target-specific credentials, smoke tests and rollback evidence. The release path here was exercised with a local fixture.
