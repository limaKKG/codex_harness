# NLP evaluation

Use this when deciding whether a model or pipeline change improves the requested task. Freeze the comparison population and baseline before inspecting candidate scores. Record whether the intended claim concerns familiar users/documents, new sources, another language or future data; split and slice choices must support that claim.

## Make the score mean the intended result

For classification or extraction, inspect label definitions, imbalance, matching rules and error costs. Distinguish exact match from partial/entity matching. For generated structured output, validate schema and required values separately from natural-language quality. For grounded answers, check correctness and support from the permitted evidence. For unanswerable cases, evaluate the expected abstention or fallback.

Inspect raw predictions beside the gold labels and scorer output. Verify stop sequences, answer extraction, normalization and empty/error handling with representative successes and failures. Missing predictions count as an outcome; silently dropping them changes the denominator.

When an automated judge is needed, preserve its rubric, model/version and prompts. Check agreement against a relevant human-labeled sample and inspect disagreements, order effects and unsupported rationales. A judge score alone is not proof of factual correctness. Use uncertainty intervals or repeated runs when sampling variation could reverse the decision, and state what population they describe.

## Optional language-model evaluation harness recipe

[EleutherAI's harness](https://github.com/EleutherAI/lm-evaluation-harness) is useful for supported language-model benchmarks and frozen custom tasks. It is not a substitute for application-specific acceptance.

Check the installed [CLI](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md) and available backend first; command forms and optional dependencies have changed. Record model/adapter and task revisions, task selection, seed/few-shot policy, chat template, system instruction, decoding and answer-extraction settings.

Use a limited run to inspect actual prompts, raw outputs and scoring, saving samples to an explicit output location. The CLI describes its limit option as testing-only. After the scoring path is correct, execute the agreed evaluation population and preserve expected, successful and failed counts. Keep smoke results distinct from full scores.

Report per-task and meaningful slice results before any aggregate. Compare the same task versions, prompts and backend behavior; do not treat differently configured leaderboard numbers as a controlled comparison. Dataset contamination or unknown pretraining overlap limits a generalization claim even when the scoring code works.

The harness repository is MIT-licensed. Benchmarks, model weights, API calls and tasks that execute generated code have separate access and execution requirements; select only the capabilities needed for the authorized evaluation. No external upload is necessary to retain local result artifacts.
