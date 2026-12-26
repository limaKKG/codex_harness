# Releasing Codex Team

Every Codex Team release needs an independent comparison with the previous release, even when the expected outcome is a maintenance tie. The release archive comes from `release-check --package`. Keep `team package` for local development and installation tests. This procedure applies to this harness itself. Other projects retain their own `run.release` commands.

## Before editing

1. Verify the last published tag and local history. Record the full baseline commit. Freeze the model, reasoning effort, host, tool permissions, task repository commits, worker instructions, test commands, budgets, repetitions, order and stop rule. Hash this protocol and its inputs outside the editable project.
2. Select real coding tasks that exercise the intended behavior. Give an independent reviewer custody of a separate unseen set. Check the actual tasks for overlap, including paraphrases. Verify the graders on unmodified code, a known solution or a deliberate fault. Include boundary cases and existing functionality.
3. Define what would justify a change. For deterministic cases use the [development gate](IMPROVEMENT.md). For generated code, choose the quality and resource criteria before running workers. Preserve unsuccessful proposals and their costs. Judge an efficiency claim separately from eligibility to ship.

## Compare matched workers

Use a fresh native assignment in an isolated checkout per version, task and repetition. Keep the task repository fixed while changing which harness issues the assignment. Alternate the starting version across pairs and reverse the order on repetition. Use the same model and effort throughout a task. Limit access to the assigned checkout. Keep hidden probes outside the worker packet.

Inspect development outputs, propose a bounded change, then freeze the reviewed integrated commit. Run the development comparison on that exact commit and compare it with the original release on the unseen tasks once. Keep both versions' observed failures. Seal every generated change, check ownership and grade from the sealed snapshot. An independent reviewer should reproduce the outcomes and challenge gaps in the checks. Retire exposed cases. A change to the candidate requires fresh evidence for the new commit.

Count a solve only when every named check passes. Report attempts, solves and passed checks, paired gains and losses, worker seconds and usage for each split. Include failures in all resource totals. Distinguish summed worker time from user-visible elapsed time. State whether setup, retries, review and grading are included. Keep measured input, its cached subset and output separate. Report charges only where the provider supplies them.

## Evidence file

Use a UTF-8 JSON file of at most 4 MiB outside the repository. The structure below uses placeholders. Replace them with measured values and full lowercase hashes. Each split requires its own nonempty list of tasks.

```json
{
  "baseline": "<previous full commit>",
  "candidate": "<integrated full commit>",
  "protocol_sha256": "<frozen protocol digest>",
  "development": [
    {
      "id": "dev-a",
      "task_sha256": "<task digest>",
      "grader_sha256": "<external grader digest>",
      "baseline": [
        {
          "run_id": "<unique run>",
          "artifact_sha256": "<sealed run receipt digest>",
          "model": "<observed model>",
          "effort": "<observed effort>",
          "status": "completed",
          "seconds": 41.2,
          "checks": {"existing_case": true, "boundary": false},
          "usage": {"input_tokens": 8250, "cached_input_tokens": 4010, "output_tokens": 720},
          "cost_usd": null
        }
      ],
      "candidate": ["<corresponding run object for each baseline run>"]
    }
  ],
  "held_out": ["<independent task object with both run lists>"]
}
```

- Hash canonical task content without the display ID. Hash the complete grader or a manifest of its inputs. Keep the task, grading code and check names fixed across versions. Repetitions pair by array position.
- Hash each run's own receipt, including its immutable submission, observed settings, usage, timestamps and grading evidence. Identical patches in independent runs are possible. Use distinct run IDs and receipt hashes. Keep raw receipts and prompts private.
- Use positive elapsed seconds and boolean outcomes. A completed attempt with failed behaviors has false checks. Keep timeouts, missing results and infrastructure errors separate. They block qualification. Never drop a failed attempt or substitute a successful retry.
- `usage` and `cost_usd` may be null or omitted. Each incomplete measure remains null in totals. Costs per solve divide the whole arm's cost by fully solved attempts and stay null with zero solves.

## Qualify the exact candidate

Use the source checkout with its own launcher. Set `study` to the absolute path of the external evidence directory. Keep the JSON reports there. Run the [normal verification](../AGENTS.md#development-and-verification), checks and fresh audit on the same candidate.

```bash
study=/absolute/path/to/your/study
previous=v0.14.0  # replace with the last published tag
candidate=$(git rev-parse HEAD)
./team release-check --baseline "$previous" --candidate "$candidate" \
  --evidence "$study/evidence.json" > "$study/comparison.json"
```

The CLI rejects invalid input, reused tasks or run receipts, mismatched model, effort or check sets, and a baseline that is not a distinct ancestor. A loss in the pass count for **any named check** or in fully solved attempts on **any task** blocks packaging. Valid regressions return a JSON report and exit 1. Malformed or incomplete evidence returns an error. Read `regressed_checks` and solve counts for each task. A pass permits ties and may contain shared failures. Review these and any resource regressions before deciding to ship. A passed comparison alone cannot establish improvement.

A reviewer must verify the hashes against the private files, examine semantic overlap, confirm the prior published tag and inspect the launch records. The CLI checks the supplied measurements for consistency. It cannot authenticate the records or prove that workers had no access to the graders.

## Package and verify

After qualification, repeat the check with the packaging flag.

```bash
./team release-check --baseline "$previous" --candidate "$candidate" \
  --evidence "$study/evidence.json" --package > "$study/package.json"
```

The source checkout must be clean at the candidate. The baseline must resolve to the highest reachable local `vX.Y.Z` release tag. The version must advance and its tag must be unused. Packaging ignores local Git object replacements, reads committed regular files and executable modes, excludes ignored local data and refuses to overwrite an existing archive. Check `package.path`, `package.sha256` and `package.previous_tag` in the report.

Verify archive contents against Git, extract it, install in fresh and upgraded disposable projects and check local overrides and existing plans. Publish only this verified archive and matching checksum with the release authorization. The local gate creates no tags, pushes or hosted releases. A person using Git or the hosting service directly can bypass it. If validation fails, keep the previous release available, preserve the receipts and resolve the failure before another release attempt.
