# A bounded consultation

Use a consultation when a material research, architecture, product or design decision has competing explanations or options. Name the decision and what could change it before assigning work. A straightforward implementation task can proceed with its builder and reviewer.

The current conversation coordinates the consultation through the host's native subagents and follow-up messages. The local ledger stores its question, evidence and decision. Start from the existing run ID and use the same project scope, task ownership and resource limits.

## Assignment

Define one question, the options worth considering, the constraints, and the criteria for choosing. State which criteria are required and which permit a tradeoff. Name a coordinator who will make or escalate the decision. Use two independent proposals when two perspectives can resolve the question. Add another participant only for a distinct missing expertise or failure hypothesis.

Reuse the relevant installed roles. Two named instances of `team_researcher` can investigate different evidence. `team_architect`, `team_designer`, `team_product`, `team_scientist` and `team_verifier` supply the relevant existing remits. Each participant receives the question, source references, criteria and output contract in fresh context where supported. Keep the initial proposals independent.

A proposal should contain:

- The recommended option and the criterion it satisfies.
- Primary evidence or an inspected artifact, with source and version or revision.
- Assumptions, costs and the strongest credible objection to the proposal.
- A check that could disprove the recommendation or resolve its main uncertainty.

Distinguish observations, author reports and estimates. Mark unavailable evidence explicitly. Inspect the underlying source before treating a peer's summary as decisive evidence.

## One challenge round

Once the independent proposals are available, exchange their concise recommendations and relevant evidence. Ask each participant for its strongest specific challenge to another proposal, the affected criterion, and evidence that would change its own recommendation. A participant can revise its recommendation after inspecting new evidence.

Run one challenge round. The coordinator then resolves contradictions using the predeclared criteria and source quality. A targeted experiment can answer the remaining question when it fits the authorized budget. If it needs further work, record an experiment task or a human decision checkpoint and continue other ready work. Do not repeat the consultation merely because disagreement remains.

Counted votes and agreement do not establish correctness. The synthesis should preserve the strongest unresolved objection and the condition under which the decision should be revisited. A reviewer can later challenge the decision against new implementation or runtime evidence.

## Decision record

Keep the record concise enough to carry into affected tasks. This is the output contract for the coordinator, rather than an enforced JSON schema.

```json
{
  "question": "The concrete decision",
  "criteria": ["Required observable outcome", "Constraint or measured tradeoff"],
  "options": ["Option A", "Option B"],
  "decision": "Chosen option or pending experiment",
  "reason": "Why the evidence meets the deciding criteria",
  "evidence": ["Source URL, artifact path or exact revision and observed result"],
  "strongest_dissent": "The objection that remains material",
  "uncertainties": ["Assumption still awaiting verification"],
  "next_check": "A bounded experiment or acceptance check with its stopping condition",
  "status": "accepted, experiment_required or needs_input"
}
```

Persist the synthesis with `team work note RUN --agent COORDINATOR_ID --text TEXT`. Keep the note within the command's 4,000-character limit. Preserve web evidence separately with `team sources add RUN --agent HOST_ID --file packet.json`, following the research reference. If the project needs a longer decision document or a prototype, assign its path to the responsible task and include that path and revision in the note.

When a missing user preference blocks the choice, record a consolidated `work note` with `--question` and use the host's available question mechanism. An answer belongs to the same run. Send the resulting decision, remaining uncertainty and acceptance criteria to every affected builder. The ledger's normal submission, independent review and checks establish acceptance of implementation.

## Research example

A scientific task can compare a simple baseline with a proposed training change. The scientist specifies the split, target metric, seeds, compute limit and success threshold. An independent researcher inspects the method and source evidence; the verifier challenges leakage, reproducibility and the proposed comparison. After the challenge round, the coordinator chooses the bounded experiment or records why the evidence is sufficient. Preserve failed runs and the strongest alternative explanation alongside the result.

## Design example

For a consequential checkout layout choice, a designer can propose a narrow-screen flow while an independent researcher studies the target task and relevant interfaces. Agree on completion, error recovery, keyboard and viewport criteria before comparing the artifacts. The challenge round should refer to actual rendered states or observed journeys. The synthesis records the chosen direction, the remaining usability risk and the next review or test. A material taste preference can be brought to the user with the concrete alternatives available for inspection.
