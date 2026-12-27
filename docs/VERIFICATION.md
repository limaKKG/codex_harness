# Verification and evaluation

## SOTA product teams

The [SOTA workflow](SOTA.md) applies two ideas from Anthropic’s work on [long-running coding agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) and [multi-agent research](https://www.anthropic.com/research/multi-agent-research-system). Keep a durable record of unfinished features and require explicit handoffs between independent workers. The following measurements come from local development runs of Codex Team.

**Live Codex pilot.** A disposable checkout started with a failing order calculation. Two product managers assigned the stock and pricing fixes to concurrent backend workers. Each change passed independent review. The teams exchanged eight messages. The integrated checkout journey and audit passed. A limit of 600,000 reported tokens stopped new work at 626,968. Raising it to 850,000 for this experiment allowed the same run to complete without repeating the fixes or checks. It took 13 model turns and 661,727 reported tokens including 522,421 cached input tokens. This small, directed exercise used a development revision. It gives no price, throughput estimate for large teams or guarantee of autonomous feature discovery.

**Controlled concurrency.** A scripted app-server supplied predetermined proposals and responses. The real controller used isolated Git worktrees, review, integration, checks and a local release command. Ten managers proposed 30 assignments across design, web and backend. Reassessment produced one more. With a fixed cap of 24 and deliberately overlapping responses, the run reached 24 concurrent worker turns. After the first wave a one-wave limit stopped execution. Resuming with a higher limit completed all 31 assignments without repeating earlier work. A separate background run completed under a cap of three. Both successful runs executed the release command once at the checked commit. Rejecting the last task prevented release.

These runs test different properties. Only the small pilot used live inference. The scripted 31-task exercise measures scheduling, coordination and recovery. The [release procedure](RELEASE.md) separately compares native coding work with the previous version and records exact candidate results in the release notes.

## UI handoff benchmarks

Version 0.16.0 adds two local workflows informed by [Google Labs’ Stitch skills](CAPABILITY-SOURCES.md#stitch-handoffs). These development tests measure specific properties in headless Chrome 159. The paired coding and previously unseen routing results belong to the GitHub release notes for the exact published commit. Keep them separate from these selection tests.

| Experiment | Comparison | New helper |
| --- | ---: | ---: |
| Intended control, 16 states | 8/16 | 16/16 |
| Intended control, five additional layouts | 2/5 | 5/5 |
| Detected style or geometry differences | 4/8 | 8/8 |
| Stable cases flagged in error | 0/4 | 0/4 |

### What changed

We ran the upstream browser extractor and its result assembly on the same prepared pages as the local helper. We checked the desired control’s fill, foreground, corner radius and padding together. The upstream method picked a button automatically. The new method requires a reviewer or worker to specify a role and a CSS selector. This extra input matters. The result measures faithful extraction for a known target.

The first matrix covered wide and narrow layouts, two themes, two pressed states and the presence or absence of a larger competing action. All eight upstream misses came from that single distractor pattern. Before editing the harness we added a distinct five-layout check. In addition to two easy cases, the target could be in the header, styled as a link or less colorful than its neighbor. The upstream link summary omits fields required here. The named method recovered all three. No hosted generation or upstream agent performance was tested.

For comparison, we checked the automatic extractor’s body, action, card, heading, link, custom property and spacing summaries for changes. Four edits changed those fields. The new check on three named elements also caught wrong action weight, grid spacing, a translated button and a horizontal page inset. Both accepted an unchanged copy, equivalent color and padding declarations and a fixed-width label change. The existing `captureWebState` layout alert caught none of these edits. Its overflow and accessibility checks serve a different purpose. A reviewer can still identify issues in its screenshots.

The two original v0.15.0 pilot workers solved both development tasks before any skill change (20/20 checks, 214.511 summed seconds, 47,983 uncached input plus output tokens). The examples required active themes and selection in an audio library and matching a local itinerary export while preserving disclosure and day navigation. An initial routing proposal treated incidental document links and provider comparisons as UI work. That could suppress verification inferred from acceptance. Narrower rules passed the 20 development requests and both existing routing sets (64 requests).

### Reproduce a browser check

Follow the [browser example](WEB-QUALITY.md#inspect-a-prepared-page) with Playwright and local pages. Our external checks exercised two widths, token overrides, matched controls, sixteen deliberate changes, tolerance and invalid selections. Inspect actual rendered evidence before accepting a handoff. The underlying assignments, controls and raw worker records stay outside the package. Local offline HTML stands in for a supplied export. No live Stitch access or automatic ranking of design taste was evaluated.

## Controller changes in 0.16.0

### Independent QA recovery

An independent check in `team run --quality max` now keeps its completed verdict across restarts. A completed failure still blocks the candidate. Correct the implementation and verify the new commit. If a check depends on timing or external state, make it deterministic before freezing the plan. To deliberately repeat a completed check on identical inputs, start a separate run.

| Observation | Action |
| --- | --- |
| Completed pass or failure | Reuse the receipt only for the same task and route identity, lane, phase, Git commit and full check, including criterion IDs. A changed input needs its own evidence. |
| Timeout, sandbox error or interruption | Use up to two automatic launches in total. Record the attempt before starting the subprocess. An interruption can consume a slot even if no log was written. Exhausted baseline attempts stop calibration without spending another plan revision. |
| Signal, failure to launch or changed checkout | Stop automatic retries for this check. During initial calibration a launch error allows one corrected plan if the revision budget permits. Investigate the executable, logs and checkout. A crash may indicate a defect. Do not treat it as a pass. |
| Missing or inconsistent completion data | Inspect the saved evidence. The controller checks the result kind, exit status, marker type, retry metadata and identity. It can reuse compatible older results. A conflicting frozen plan cannot be approved by requesting a retry. |

Run `team status RUN --json` and inspect the named log. After addressing an execution problem, use `team resume RUN --retry-qa` on a failed or paused maximum quality run. The controller records a new counter under the run lock and grants a fresh budget to unavailable checks, including signals. Completed results and frozen plans stay intact. The option applies to the run, so review all unavailable checks first. A normal resume does not reset the budget. Native claims, ordinary project checks and release commands keep their own rules.

### Independent coding results

**The controller eliminated 24 repeat launches and preserved every verdict.** The three previously unseen tasks earned 45/45 points with the original briefing. All six correct implementations passed the workers’ tests. The tests detected the three original defects and all nine injected faults by assertion. No setup errors occurred. The controllers agreed with the direct executions on all 54 requests each.

| Independent task | Points | Faults caught | Launches, old → new | Probe seconds, old → new |
| --- | ---: | ---: | ---: | ---: |
| Track changes in skill resources | 15/15 | 3/3 | 14 → 6 | 3.9663 → 1.7314 |
| Reconcile partial and out-of-order token updates after restart | 15/15 | 3/3 | 14 → 6 | 2.9459 → 1.2696 |
| Parse wrapped descriptions while preserving existing formats | 15/15 | 3/3 | 14 → 6 | 2.9405 → 1.2408 |
| **Total** | **45/45** | **9/9** | **42 → 18** | **9.8527 → 4.2418** |

| When the check ran | v0.15.0 launches | Revised launches | v0.15.0 seconds | Revised seconds |
| --- | ---: | ---: | ---: | ---: |
| 18 initial requests | 18 | 18 | 4.1607 | 4.2345 |
| 36 resume requests | 24 | 0 | 5.6920 | 0.0073 |

First requests took 0.0738 seconds longer in this single comparison. We cannot establish a change in first-run speed. The two resumes previously relaunched the 12 completed failures twice. Across all requests, reusing those results saved 57.1% of launches and 56.9% of probe time. Projects with few interrupted or repeated requests should expect smaller savings. A reviewer rebuilt the 18 Git trees, reproduced all 45 scores and checked the 108 recorded requests against the direct results.

The independent workers used 284.188 seconds in total and 22 tool calls. The host reported 49,932 uncached input tokens, 732,751 cached input tokens and 11,472 output tokens. Uncached input plus output totaled 61,404 tokens. Generation happened once per task. The study provides no estimate of savings in generation time, tokens or money. The scores were already at the maximum. We found no evidence that the revised controller improves the generated fixes themselves.

### Experiment design

We followed the [comparison procedure](IMPROVEMENT.md) on real changes in this repository. Independent authors prepared separate development and final assignments with hidden checks, independent implementations and three single-fault versions apiece. We verified their file digests before evaluation. The original code passed 5/24 hidden development checks and 6/24 final checks. The independent implementations passed 24/24 in each set. Each injected fault escaped its focused public command and failed a distinct hidden check in its task.

Each worker changed one production module and wrote a test file in an isolated v0.15.0 checkout. We used one native assignment per task with the opt-in briefing, the same host model and effort, and a 300-second budget. The score per task combined eight hidden behaviors, one public command, two green test suites on the worker and reference solutions, a detection on the original code and three fault detections. Only assertion failures counted as detections, and only when both correct implementations passed. Import errors, empty or skipped-only suites and setup failures earned no credit.

We required a gain on at least two development tasks without a loss before changing worker guidance. All three development solutions already scored 15/15. We retained the briefing and used the same worker outputs for the two controller versions. The experimental fixes stayed in disposable repositories.

For each worker’s tests, both engines evaluated the same six Git trees using the desktop Codex sandbox with networking disabled. Each tree had an initial request and two ordinary resumes, reopening SQLite each time. Engine order alternated by task. The threshold was fewer launches on at least two tasks with no changed substantive verdicts. The timers cover `QualityGate.probe`, including worktree preparation and execution. They exclude opening the database, coding, grading and orchestration. This measures a repeated verification workload. An uninterrupted successful check already needed only one launch.

### Development results

The workers repaired overlapping trace spans, conflicting package-manager hints and cycle membership diagnostics. Their tests detected all nine injected faults and the three original defects. The workers used 305.706 seconds in total, 40,303 uncached input tokens, 573,504 cached input tokens and 11,152 output tokens in 19 tool calls. Uncached input plus output totaled 51,455 tokens.

| Development comparison | v0.15.0 | Revised controller |
| --- | ---: | ---: |
| Sandbox launches across 54 requests | 42 | 18 |
| Total probe seconds | 10.7251 | 4.5696 |
| Verdicts matching the direct execution | 54/54 | 54/54 |
| Launches on a timeout across three requests | 6 | 2 |
| Launches on a completed failure across three requests | 3 | 1 |

The first proposal also cut launches from 42 to 18 (11.1932 to 4.7787 seconds). Review found four gaps involving a conflicting legacy digest, a missing marker, a future retry counter and a conflicting live identity. We rejected that revision, added tests and repeated development on the reviewed fix. A cancellation simulation followed by two reopens consumed two starts in total instead of three. A CLI fixture with one unavailable check completed after explicit recovery with one more launch. A separate mixed fixture kept an assertion failure red.

Five malformed examples passed the old evidence helpers. The new helpers rejected all three non-boolean marker values and both impossible diagnostic exit codes. In a supplementary development diagnostic, we altered one field at a time in copies of the three workers’ actual passing receipts. Omitting the marker, giving it an integer value, removing the log path or setting the attempt to zero yielded 12 false acceptances on v0.15.0 and zero on the revised controller. Both accepted all three intact originals. These were deliberate data faults. They do not measure their frequency in ordinary usage or establish tamper resistance.

### Follow-up audit

After the independent experiment, a reviewer found a different way a damaged receipt could hide a failure. A check printed the regression marker and exited successfully. Changing the saved marker flag from true to false could override a complete marker line in the retained log. The follow-up fix rejects that contradiction. The first line of a full 4,000-byte tail may start in the middle of a longer line, so a suffix there cannot independently establish a marker. A full-log positive remains binding even if the tail has scrolled past it.

Separate sandbox checks reproduced and then blocked two such false passes, retained a valid truncated suffix and rejected a marker outside the tail. With a fixed plan fixture and three available revisions, baseline planning calls fell from four to one for a signal and from four to two for a missing executable. Each case launched its original command once and now names the log and recovery option. A corrected executable can still calibrate.

We repeated only the development replay on this correction. All 54 requests matched the frozen controller’s outcomes, attempts and launch counts. The independent timings above describe the earlier frozen comparison. They do not measure the additional audit fix.

### Scope and reproducibility

The comparison used v0.15.0 (`813f208`) and the frozen implementation (`cfd313f`) before this documentation change. All six workers used the same host-reported model (`gpt-6.3-astra`) and effort (`max`). Each result came from one assignment on one host. The timing sums cover sequential requests to the probe function. They exclude the rest of the controller and do not estimate a full unattended job. The worker times are sums of host task durations, so overlapping work counts separately.

The tasks were isolated by workflow in this repository. Independent authors prepared the final controls before tuning and we opened them after freezing the controller. Access separation was procedural. Raw attempts, fixtures, Git trees, timing data and private graders remain local. The control panel is retired. Use fresh assignments for another comparison. Run `python3 -B -m unittest tests.test_probe_replay tests.test_probe_recovery` to exercise the durable regression tests with a local controller fixture. The paired coding and packaging checks in [the release procedure](RELEASE.md) still apply to the next release.

## Version 0.15.0 coding experiment

**The opt-in briefing used fewer tokens on the independent tasks. It failed the speed target.** The default handoff stays unchanged. A coordinator can request `work claim --briefing` to send guide text once, keep the original ownership and evidence requirements and encourage workers to group related tool calls.

### Independent results

Four real Python maintenance tasks each ran twice per version, with the starting order reversed. All eight attempts on each side passed the eight external checks and public import check per task. The unmodified task tree passed 9 of 32 external checks. The independent reviewer reproduced all 198 outcomes across development and final runs, including the 22 public commands.

| Held-out measure | Original | Briefing | Change |
| --- | ---: | ---: | ---: |
| Solved attempts | 8/8 | 8/8 | 0 |
| Checks | 72/72 | 72/72 | 0 |
| Worker seconds per solve | 52.755 | 53.302 | +1.0% |
| Cached input | 1,126,984 | 1,067,263 | −5.3% |
| Uncached input | 69,439 | 66,076 | −4.8% |
| Output | 16,471 | 16,726 | +1.5% |
| All input plus output | 1,212,894 | 1,150,065 | −5.2% |
| Uncached input plus output | 85,910 | 82,802 | −3.6% |
| Tool calls | 39 | 38 | −1 |

The host supplied no billing amounts. The last token sum was our prespecified resource measure. Dollar savings depend on rates. The new handoff saved 3,363 uncached and 59,721 cached input tokens while generating 255 additional output tokens.

| Task, two attempts per side | Worker seconds, original → briefing | Uncached input plus output, original → briefing |
| --- | ---: | ---: |
| Preserve fenced examples during guide updates | 81.753 → 85.753 | 17,958 → 16,957 |
| Discover JavaScript package managers | 93.008 → 94.550 | 20,158 → 17,911 |
| Match overlapping Chrome trace events | 128.896 → 125.362 | 26,307 → 23,872 |
| Report only actual dependency cycle members | 118.384 → 120.749 | 21,487 → 24,062 |
| **Total** | **422.041 → 426.414** | **85,910 → 82,802** |

Four of eight pairs ran faster. The change ranged from 13.245 seconds faster to 15.610 seconds slower. Six pairs used fewer uncached input plus output tokens. After summing repeats by task, only one task ran faster and three used fewer of these tokens. A transfer signal required no quality losses and either two distinct quality gains or both resources improving overall and on at least two tasks each.

**A scoring gap matters here.** After scoring, the reviewer tried two overlapping trace starts with identical identifiers. One briefing-generated patch dropped an outstanding start. The other briefing attempt and both original attempts handled it. The frozen score stays unchanged. This missed behavior and the ceiling on the scored tasks rule out claiming a quality improvement or equivalence. The generated patches were isolated experiments and are excluded from the delivered harness.

### Development and controls

The original claims repeated the full project guide. After inspecting development results, we combined a single copy of each guide with a brief suggestion to batch work. On these three assignments the saved JSON packets shrank from 43,449 to 25,638 bytes. An independent test also found a small claim without guides or skills that grew from 992 to 1,159 bytes. The two parts of the change were tested together.

Development covered dependency stalls, first-pass review metrics and benchmark input validation. Both versions solved 3/3 with 27/27 checks. Summed worker time fell from 146.504 to 126.564 seconds (−13.6%). Uncached input plus output fell from 35,567 to 33,701 (−5.2%), with one task using more. All three ran faster. We allowed at most two proposals. With quality tied, a proposal needed lower time or fewer uncached input plus output tokens on two tasks and in total, without increasing the other total. The first proposal qualified and was frozen before final tasks were disclosed.

The pilot compared `17a821d` with the isolated handoff change, subsequently integrated as `4e1977c` with the same Git tree. Each worker used the same v0.14.0 task tree, host-selected model and maximum reasoning effort, empty explicit skills, one isolated attempt and a 300-second limit. Timing covers host task start to completion including local checks. Preparation, queueing before the task, review, grading and packaging are excluded. Workers ran concurrently. These totals measure worker time. They cannot establish end-to-end user latency.

The frozen protocol manifest has SHA-256 `383f9534e293bc0de6980a747375c0b0ecc43517516d386ad3ea306507677b13`. The holdout was controlled by the reviewers under the same local account. This is a small, single-repository study. Results concern this handoff only. The [release procedure](RELEASE.md) requires its own evidence against the exact integrated candidate.

## Version 0.14.0

### Can the selector handle mixed instructions better?

On 56 unseen English and Russian requests, the revised selector matched the full expected set of skills **44 times, up from 41**. Three requests improved, none regressed and 53 tied. The gain was **5.36 percentage points**. Twelve requests still failed. The largest remaining gap by proportion was incidental references, where both versions matched 4 of 8.

| Independent cases | 0.13.0 | 0.14.0 selector |
| --- | ---: | ---: |
| Named methods | 14/22 | 16/22 |
| Acceptance criteria | 14/16 | 15/16 |
| Incidental references | 4/8 | 4/8 |
| Ordinary instructions | 5/6 | 5/6 |
| Explicit overrides | 4/4 | 4/4 |
| **Total** | **41/56** | **44/56** |

English rose from 20/28 to 21/28 and Russian from 21/28 to 23/28. Across both languages, individual missing skills fell from four to two and extra skills from 14 to 12. A request can have both kinds of error.

An independent scientist wrote and sealed the final cases before the selector edits. A separate reviewer checked for duplicate prompts against the development and published data. The reviewer compared `02840db` with the frozen selector at `757ca07` once, after revision and review. All 112 executions completed. Each of the 27 mismatches produced the marker and exit 1. The ordinary benchmark returned 1 because the candidate had residual failures. The final set stayed local, with SHA-256 `75606dd8dd106c5a0baebc1cc2a88e60462d6925f153047a01224961f4bda37a`.

### What changed during development

We adapted the [RSIBench protocol](https://arxiv.org/html/2612.41450v1) to a deterministic component. Earlier reviews repeatedly found problems with mixed requests. We froze 28 existing cases and 36 new ones, then allowed two selection rounds and one review repair. Only `selection.py` changed in the experimental commits. The same external driver compared the entire skill set once per case with a ten-second timeout. Each proposal needed at least two distinct gains and no losses. Local OpenResearch runs and the [executable comparison](IMPROVEMENT.md) agreed.

| Development step | Exact matches | Missing skills | Extra skills |
| --- | ---: | ---: | ---: |
| Original selector | 46/64 | 9 | 10 |
| Recognize alternatives and trailing exclusions | 55/64 | 9 | 0 |
| Keep affirmative requests after exclusions | 64/64 | 0 | 0 |
| Restrict the new exclusions after review | 64/64 | 0 | 0 |

The second proposal used the first revision and its remaining failures. A reviewer then showed that a condition about login could suppress a request to fix React checkout. Russian “кроме” could also introduce an additional method. The rejected draft failed six new conditional checks. The repair restored all six and preserved the additive requests. These diagnostics were visible to the author. All 100 earlier published outputs, including known failures, stayed unchanged.

The [regression tests](../tests/test_contextual_routing.py) and an additional 72 paired planner probes checked method selection. The unattended planner used simulated task generation. The [gate tests](../tests/test_improvement.py) cover repeated wins, regressions, duplicate commands, inconclusive outcomes, mutant separation and default behavior. An extracted archive installed in fresh and upgraded Git fixtures for all three hosts. The upgrade preserved an existing plan, a custom skill and fixed scheduling settings.

Only three pairs changed in a small, manually labeled synthetic sample. The study measures routing. Live agent task quality, cost, speed and the separate contribution of recursive revision remain unknown. Use fresh final cases for the next experiment.

## Version 0.13.0, 22 December 2026

### Automatic defaults

Disposable Git projects exercised `team work start "objective"` after installing each host separately and all three together. A single managed host selected its own provider. The combined installation selected Codex. Codex exposed nine models and Antigravity returned 23 entries. A launch preview used the selected Antigravity session ID. Harmony selection was checked with a synthetic catalog because the live list omitted it. Claude Code retained host selection. A simulated missing Codex CLI produced a warning and a host-managed ledger in an unconfigured project.

An upgrade from 0.12.0 preserved an earlier ledger with its original scheduling and model policy. New runs inherited automatic defaults. A separate configuration check preserved a fixed worker limit, split profile, custom role and checks across an upgrade. A one-run override left those files unchanged. With a saved ceiling of 100 the native scheduler recommended 100 independent reads or 50 writers. Free host capacity of three or zero limited recommendations accordingly.

A controller paused at a question on 0.12.0 resumed on 0.13.0 with the same four model routes, settings and director thread. On a separate managed upgrade, the three remapped roles kept their explicit model and effort settings. Replaying a saved provider inventory produced the same task and reviewer choices as discovery.

The unattended command ran without flags against the existing offline Codex stand-in. It saved eight routes, accepted a validated legacy lead response without retries and applied the reviewed revision. Separate checks rejected invalid limits and malformed lead responses. These exercises measured scheduling and model selection. No live parallel inference, quota or cost was measured.

## Version 0.12.0, 22 December 2026

### Automatic scheduling and model choice

An offline Codex app-server stand-in held work requests open until the target number had arrived. Two direct batches each used 100 independent reads, a ceiling of 100 and a separate delivery turn. The first reached 100 simultaneous lightweight requests. The second marked every task as critical research and reached 50. Both finished. The native ledger recommended 100, three and zero workers as reported free host capacity changed. Its collector stayed blocked on all 100 inputs. These are scheduling measurements. Actual provider throughput, rate limits and inference cost remain unmeasured.

A separate two-writer controller exercise paused at the turn limit. Removing its saved Astra entry blocked resume. Restoring it alongside a numerically newer version kept all eight routes unchanged through a rejected change, revision, review and configured project check. A fresh preview selected the newer version. Synthetic tests covered hidden models, lost image support, unsupported efforts, missing pins and malformed inventories. A mixed-weight replay distinguished one second of room for a writer from 101 seconds of room for a lighter reader.

Codex CLI 0.179.0 returned nine visible models. Antigravity CLI 1.5.31 returned 17 entries including two Orchestrator variants. Harmony was absent. Its deep-session preference was exercised with a synthetic inventory. A stand-in CLI recorded the requested model, directory and plan mode for author and review sessions. Concurrent launches for the same assignment and retries while the process was active were rejected. A separate ledger read succeeded during the session.

In a temporary home, Antigravity listed all nine generated role files when a discovery manifest pointed to copies enabled as main agents. It omitted subagent-only definitions. This confirms parser compatibility for the documented tiers. Discovery in a trusted live project, child model execution and real parallel inference remain unverified. Project and user permission settings were left intact.

An extracted 0.12.0 archive matched all 213 tracked files. A fresh installation and an upgrade from 0.11.0 in disposable Git projects provided all three host adapters. Both preserved the checkout revision. The upgrade also preserved a manually configured worker limit and custom Codex host settings.

## Version 0.11.0, 22 December 2026

### Parallel launches

The [capacity examples](ORCHESTRATION.md#running-up-to-100-workers) use two different launch paths. The checks below used disposable Git repositories and scripted participants. No live model or provider capacity was measured.

| Exercise | Observation |
| --- | --- |
| Direct read batch | A local app-server stand-in withheld all work results until it received requests from 100 distinct workers on separate threads. All 100 completed before the director's delivery turn. A copy capped at 99 timed out with zero work responses and no delivery. |
| Direct write batch | Each of 100 concurrent scripted authors edited one distinct file in an isolated worktree. There were 100 separate review turns and 100 integrated commits. The aggregate check verified every file. Delivery used 201 turns in all and the original checkout changed only on apply. |
| Refill and resume | Seven assignments ran through a limit of three. In a separate six-task run, a token stop left one task complete. Resuming at higher capacity launched only the other five. |
| Native ledger | Six reported free slots yielded six recommendations. With enough capacity, 100 claims occupied separate worktrees. A further claim at capacity failed. A collector stayed blocked at 99 integrated tasks, then received 100 ordered handoffs with current Git artifacts. |
| Interruptions | A second cancellation during a Git operation had allowed the lock to open early. With the fix, cancellation during a real cherry-pick waited for Git and resume kept one reviewed commit. |

Review also caught a budget bypass. A paused two-task batch could complete after its task limit dropped to one. The controller now checks both the saved task count and the minimum total turns before connecting. A repeat rejected either undersized budget with zero starts, then completed in three turns after restoring both limits. The original manifest had been removed.

A responsiveness check sent local replies during six concurrent edits with a deliberately short 75 ms deadline. Moving worktree setup and sealing off the response loop helped, but synchronous integration still delayed the last review. With serialized Git integration also moved off the loop, all 12 work and review requests met that deadline in the replay. A separate blocked-write check confirmed that the RPC deadline includes writing to the pipe. These observations concern local scheduling and transport only.

After an interruption during conflict resolution, an early build applied the same edit twice. The controller now records the reviewed replacement and checks its exact Git marker on resume. The replay retained both authors’ changes once each.

## Version 0.10.0, 21 December 2026

### What the checks caught

The [worked example](ORCHESTRATION.md#one-contract-two-consumers) ran in a disposable repository using the documented native plan. Both consumers received the same reviewed schema. The server deliberately accepted an order with no ID. The integration check failed and blocked delivery. A scoped repair changed the server, the configured check passed, and the previous revision could no longer be accepted. This fixture uses scripted participants, Git worktrees and executable Python checks.

The [unattended fixture](../tests/test_criterion_coverage.py) gave a writer two criteria. The initial QA lanes covered the first. The controller requested an additional probe for the second and caught a candidate that passed only the first. Resume and repair used the new revision. This test simulates model responses. [Other cases](../tests/test_repair_handoffs.py) replay interrupted integration, task ordering and read dependencies.

An upgrade test paused a v0.9.0 maximum-quality run after seven turns. In the first candidate, a new trigger for “webhook” changed the assigned skills and the identity of the frozen checks. The controller repeated QA planning and exhausted the nine-turn budget. The repaired controller keeps the saved skill list, including an empty one, when the task contract is unchanged. The same fixture then completed in nine turns using the three original QA lanes. A second replay changed the wording that a new probe would have received and confirmed the existing plan survived. Both replays used the v0.9.0 test agent. An upgraded matcher applies to fresh tasks.

A native [extension test](../tests/test_coordination.py) also reproduced a failure after two ordered writers completed and the first needed a final repair. Adding an unrelated task used to flag the second writer as a conflict. The planner now recognizes the work that had already integrated before the repair. New overlapping writers still require ordered dependencies. Consumer handoffs still include only their declared inputs.

The event replay reproduced the [historical capacity estimates](ORCHESTRATION.md#where-time-went-in-seven-completed-runs) for 48 tasks in seven runs. Older records cannot separate review assignment from review duration. Raw runs stay local. The simulation and optional LangGraph experiment in the study measure scheduling behavior. Live model speed, cost and artifact quality require separate measurements.

### Bilingual routing pilot

Three agents used catalog descriptions to label synthetic requests. Each set has 12 English and 12 Russian examples, four per stage. The first two sets share some themes, including appointment reminders, invoice diagrams and image masks. Treat them as diagnostics. Their prompts were withheld from the initial routing implementer. After scoring, we used the failures to refine the rules. Those final scores measure regression coverage on known examples.

The [travel and events set](experiments/skills-transfer.json) was frozen separately. Its text, expected methods and scores stayed hidden from the final implementer until the revised selection code was sealed. On this set the new selector matched **15 of 24** requests, up from 12. It found 9 of 18 expected methods and correctly left all six unrelated cases empty. It still missed nine methods. The final refinements made no difference on that set. All three sets are now public examples. Use fresh private cases for further tuning.

| Cases | Earlier selector | Contextual rules | Final rules | Final missing / extra methods |
| --- | ---: | ---: | ---: | ---: |
| [Challenge](experiments/skills-challenge.json) | 8/24 | 15/24 | 20/24 | 3 / 1 |
| [Validation](experiments/skills-validation.json) | 14/24 | 17/24 | 24/24 | 0 / 0 |
| [Travel and events](experiments/skills-transfer.json) | 12/24 | 15/24 | 15/24 | 9 / 0 |

An exact match requires the entire expected set, regardless of order. The final column counts individual skill names. To reproduce the earlier columns, use the same JSON files with the evaluators at `98a152a` and `b0698d8` respectively. The separate [development set](experiments/skills.json) stayed at 28/28, including two explicit overrides.

The first sample still exposed missed domain terms and one incidental administrative match. For example, a backend title can hide a security requirement expressed only through acceptance keywords. Name `$security-engineering` in that criterion, or choose explicit `skills` when planning. The labels reflect individual judgment. These small samples measure assignments only. Actual agent behavior and downstream product quality remain unmeasured.

From the checkout, replay each file separately. A mismatch produces a report and exit code 1. Treat that as a diagnostic when running the challenge files.

```bash
./team capabilities --evaluate docs/experiments/skills.json
./team capabilities --evaluate docs/experiments/skills-challenge.json
./team capabilities --evaluate docs/experiments/skills-validation.json
./team capabilities --evaluate docs/experiments/skills-transfer.json
```

## Version 0.7.0, 16 December 2026

The [product research comparison](PRODUCT-RESEARCH.md) records the baseline, masked grading, timing and selection limits. This release adds two skills to the earlier 17 and extends three business workflows. The historical results below apply to their named versions.

## Version 0.5.0: domain skills, 1 December 2026

The library expands from five to 17 skills while retaining nine native roles and the existing verification/repair engine. Four research streams recorded 51 source groups with reading limits; a separate API pass captured 40 repository metadata snapshots. The [source registry](capability-sources.json) and [selection record](CAPABILITY-SOURCES.md) distinguish source reading, license evidence, adoption fit and tool-execution limits.

### Content and portable installation

Independent reviewers read each domain pack and checked material claims against primary sources. The assembled library passed all 17 skill validators, 50 canonical-to-installed-layout file comparisons, relative-link checks and role mappings. The existing 29 controller tests passed in 21.607 seconds on the assembled working tree. PyYAML was used only in temporary skill-validator environments; the shipped controller remains standard-library Python.

Temporary integration probes exercised actual fresh Codex/Claude installations, repeated installation, archive extraction and installation from the extracted copy. Both hosts received 17 skills and 50 skill/resource files. An actual source snapshot of v0.4.1 was installed and upgraded: edited managed skill/reference files, a custom project skill, authored project guidance and manual disabled-agent/concurrency settings were preserved; unchanged managed files refreshed. CLI list/detail worked outside Git and unknown names failed clearly. Additional packaging probes exercised future synthetic skills, nested assets/scripts, executable modes, malformed metadata and unsafe symlinks.

The first assembled link check caught a staging filename collision that had placed the user guide in the routing-reference location. The reference was corrected and the same check passed. No repository test files were added. Required native release checks repeat the existing suite and complete installation/provenance/architecture acceptance probe on the exact sealed delivery snapshot; its receipts and fresh audit remain in the local run ledger.

### Frozen-input reasoning pilot

Two fresh native agents assessed the same three supplied proposals: a contaminated NLP comparison, a video-detector data/evaluation/deployment mismatch, and an HFT replay with timestamp, fill, cost and selection problems. The general-guidance condition could use the existing research-lab skill; the first expanded condition explicitly loaded the relevant NLP, CV and quant skills. Both received the same task and approximately 400-word-per-case output target. Source browsing was allowed in both conditions. This tests explicit skill use, not the host's automatic discovery.

Seventeen binary criteria were written and hashed before either assessment. Output labels were randomized after collection; an independent grader received only raw cases, the frozen rubric and anonymized case outputs. The grader checked arithmetic and evidence quotes without seeking the condition mapping. Conditions were revealed only after grading.

| Condition | NLP | CV | HFT | Total |
| --- | ---: | ---: | ---: | ---: |
| Existing general guidance | 5/5 | 4/5 | 7/7 | 16/17 |
| First expanded-skill candidate | 4/5 | 4/5 | 7/7 | 15/17 |

The first skill candidate did not improve this pilot. It omitted requested latency evidence in the NLP handoff; both conditions omitted explicit CV class-convention verification. Two concise skill requirements were then added: quality/resource/latency evidence or explicit unavailable measurements for NLP comparisons, and validated coordinate/class/background/ignore conventions for CV loader/annotation handoffs. The original scores and unchanged rubric are retained.

A fresh-context replay after that repair scored NLP 5/5, CV 5/5 and HFT 6/7 (16/17). Both targeted omissions were covered, but the HFT handoff omitted explicit controls for a later trading rollout. The rubric remained unchanged. This prompted one conditional quant handoff requirement and a scoped same-worker correction; the passing NLP/CV case records were preserved.

The same worker then corrected only the HFT next-action/evidence handoff. Independent regrading verified unchanged NLP/CV records and rechecked all seven HFT criteria: the guided repair reached 17/17. Original pilot and replay artifacts remain intact. This demonstrates a bounded review-and-repair cycle on known cases; it does not turn the unfavorable first comparison into evidence of general skill superiority.

This is a small exploratory reasoning exercise, not executed model training, a hardware benchmark, a market backtest or a productivity comparison. It has one sample per condition and no separate child-model/token/cost measurements. It cannot establish general quality uplift, speedup, trading edge, broad skill activation accuracy or SOTA status. A replay after inspecting failures is a targeted repair check rather than a new held-out comparison. The raw cases, rubric, outputs, grading and tool receipts stay outside the repository in native run `20261201-acfebb6c17` and its local artifact directory.

### Remaining runtime limits

Optional tools are documented recipes. This expansion did not run GPUs, mobile hardware, financial data-provider accounts, exchanges, production deployments or every upstream framework. A passing source review or installer probe does not establish those runtime capabilities. Claude project files were installed and checked; this turn did not perform Claude inference. The current native host supplies delegation and continuation, and actual project acceptance still requires its relevant browser, device, service or experiment evidence.

## Version 0.4.1: completion gates and design work, 30 November 2026

This revision adds one focused `design-quality` skill and a bounded consultation reference. It retains the nine native roles. The audit found a missing design acceptance procedure, rather than evidence that another frontend persona would improve results. The consultation preserved the counterargument: a project-specific frontend role may become useful when stable component, state and verification constraints repeatedly disappear during handoff. That requires a project-level comparison before adding it as a default.

### Reproduced completion failures

Temporary checks reproduced these failures before the fixes:

| Failure | Enforced behavior |
| --- | --- |
| A passing review or delivery could include unresolved findings/remaining work or blank evidence. | Contradictory pass verdicts are rejected, including cached verdicts. Evidence text remains a model claim that needs independent checks. |
| A native run could replace its failing acceptance command with a trivial passing command. | Commands are pinned at run start or first execution; additions are allowed while preserving existing commands and order. Replacements, removals and reordering are rejected. This does not freeze the semantics of test source code. |
| The unattended controller could reuse a passing check at the same commit after ignored runtime files changed. | Checks rerun in a fresh retained snapshot, share build outputs within the batch, and fingerprint the actual runtime tree. Completion rejects subsequent runtime drift. |
| A fresh build at the same commit could reuse an audit for a different runtime. | Audit and delivery cache identities include the checked runtime, command fingerprint and checked location. |
| Moving checks into a snapshot left release commands without the build outputs they had verified. | Release runs against the accepted checked workspace with resumable, once-only command receipts. |

The native command-preservation regression also completed a real failed check → repair → independent review → integration → passing recheck → finish in one run. An initially empty configuration could acquire checks later. The final existing suite passed 29/29 in 19.931 seconds. No new test files were added to the repository; the existing suite and external temporary reproductions supplied the checks.

Additional release reproductions verified artifact availability, two-stage interruption/resume without repeating a completed stage, rejection of workspace/command drift and protection of the integration/original HEADs. Release snapshots remain detached and expose `CODEX_TEAM_DELIVERY_BRANCH` and `CODEX_TEAM_DELIVERY_COMMIT`. An auditor was invoked again for changed runtime evidence instead of reusing its earlier pass. These were disposable local subprocess commands, not external deployments. Migration of an older partially executed release was not exercised.

### Live UI repair experiment

Two real native children received the same Service Desk brief and byte-identical HTML/CSS/JavaScript starters. The API was fixed outside their repositories. One child worked alone; the other used the design workflow and native ledger. The harness kept the tightly coupled interface with one builder. Independent review and browser verification supplied distinct work, instead of dividing components among unnecessary writers.

| Artifact | First candidate | Repaired candidate |
| --- | --- | --- |
| Single agent, anonymous A | `40aeeeb0ed807a924bf8f649d2cf5587cec0afeb` | `4cfac8061d5d0c42c4d1a579cee022abd8aef3ca` |
| Harness, anonymous B | `3e6af4422dec6741a40e535c64a68774443ad58a` | `1cf076c2f2c8169a5f65ac5f958a9406a1c0addc` |

The blind source reviewer found a loading-error recovery defect in A: typing a search after an initial HTTP 503 removed Retry and falsely displayed an empty queue. The coordinator reproduced it in the browser. In B, a controlled response-ordering reproduction showed that a late detail GET could replace a successfully saved version 2 with version 1 and hide the saved note. That race was reproduced with actual application functions and simulated fetch/DOM, not a delayed-GET browser experiment.

Both original children repaired their own findings. The same external regression fails the original artifacts and passes both repaired artifacts. Another independent reviewer checked B's exact sealed revision and nine additional response-order/focus cases. The coordinator also observed the repaired pending-save close/focus behavior in the browser. The harness ledger records first submission → independent `revise` → second submission → independent `pass` → integration → checks → separate final audit → `complete` under the same run, `20261130-973e148159`. Its integration commit is `005fe79774441f0f16e98220deb0e882299b915b`. The final auditor confirmed served file identity, API state, browser evidence and the unchanged checked runtime. The original project checkout remained at its base.

Actual browser observations included title/customer search and status filtering, request details, empty-result recovery, saving and reload persistence, request-isolated drafts, explicit discard, HTTP 503 save preservation/retry, HTTP 409 reconciliation with retained local and server notes, keyboard editing/saving and return focus, and rendered phone layouts. Repaired candidates were rechecked for the affected loading, draft, keyboard, save and conflict behavior. The repaired harness candidate additionally saved at measured widths of 390 and 320 CSS pixels; at 320, document scroll width and dialog width were also 320. API receipts for its failed-save/retry showed `[503, 200]`, version 2 and exactly one appended note. A syntax-only command was not counted as UI acceptance.

A separate reviewer inspected anonymous desktop and phone captures. A scored 7/8 and B 8/8 across hierarchy, readability, consistency and responsive composition. A's inset phone panel used less width and required scrolling to its actions; B kept its actions visible. These are one reviewer's visual judgments. They do not establish user-research results, measured accessibility compliance or production usability. The repairs changed JavaScript only, so the original visual comparison remains attributable to the same HTML/CSS.

This is an exploratory capability and repair demonstration, not a completed controlled productivity benchmark. The six-minute generation target was exceeded by B (approximately 7.3 minutes versus A's 5.6). The follow-ups supplied each candidate's actual review finding rather than the originally proposed identical save-failure prompt. Browser journeys used sequential state, some different records/note strings and different injected delays rather than resetting every family exactly as the private protocol proposed. The A/B labels concealed workflow from reviewers but were assigned directly, not randomly. Consequently no paired `/9` benchmark score, causal skill benefit, cost advantage or SOTA claim is made. Child model/usage measurements were not separately exposed. The earlier 58/58 comparison below still shows no measured quality advantage and substantially greater orchestration time on its small fixture.

Local provenance is available through `/tmp/codex-ux-proof.json`, the fixture's API receipts and `/tmp/codex-ux-visuals/browser-journal.json`; screenshots and raw traces remain local. These paths are temporary evidence, not packaged runtime dependencies. The recorded hashes, outcomes and limitations above remain in the repository.

### Portability and operating limits

The actual 0.4.0 archive was installed into a disposable project and upgraded to 0.4.1. Nine authored files, including guidance, host configuration, custom roles and edited managed skills, remained byte-identical. Fresh installation supplied five skills and nine roles per host. Claude's project-agent command discovered all nine. Claude inference remains unverified because that account was not logged in during the earlier execution check.

The native host supplies reasoning, spawning and continuation; the ledger enforces transitions and retains evidence. Supported Codex Goal mode can continue the host loop across turns. The ledger alone cannot wake a closed chat. The separate unattended controller supplies its own inference loop. UX/UI acceptance still requires an available browser/device surface and actual inspection. Consultation records evidence, dissent and a decision; agreement is not a correctness oracle. Invocation syntax and project-specific extensions are documented in [the specialist guide](SPECIALISTS.md).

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
