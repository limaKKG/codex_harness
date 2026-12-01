# Adaptation and supervision

Read this when changing model weights or repairing a training pipeline. Start with examples of the behavior that must improve and a held-out task comparison. A new factual corpus may be better addressed through retrieval; a repeated formatting, extraction or instruction-following defect may justify adaptation. Preserve the user's chosen framework when it can answer the question.

## Choose a method from the data

SFT needs valid target behavior. Preference methods need meaningful comparisons, with a consistent prompt and a defensible chosen/rejected distinction. Reward-based methods need a reward that discriminates the desired result; test obvious exploits and incorrect outputs before spending on optimization. Do not select a method because its name appears in a benchmark.

Inspect examples from different sources and sequence-length ranges. Confirm that labels, tool messages and structured outputs agree with the intended inference contract. Keep source-document or conversation groups together when evaluating generalization to new groups. Preserve data provenance and model/data rights separately from package licensing.

## Validate the actual supervised tokens

[TRL's SFT documentation](https://huggingface.co/docs/trl/en/sft_trainer) distinguishes language-modeling, prompt/completion and conversational data. Check the installed version, trainer and collator before choosing flags.

Render representative examples through the actual preprocessing path. Inspect tokens, special tokens, end-of-turn behavior, truncation and the loss mask. Confirm that the chat template is applied once, that intended targets receive supervision, and that padding or unwanted user/tool content does not. An accepted dataset schema can still produce all-masked labels or train the wrong part of the conversation.

Assistant-only loss depends on a compatible chat template. Packing and truncation change the effective examples; measure their impact on long examples rather than assuming a throughput option preserves supervision. For vision-language adaptation, confirm image-token integrity and memory capacity; disabling truncation is a conditional tactic, not a universal configuration.

## Optional Transformers, TRL and PEFT recipe

Use these libraries when they are already present or their capabilities fit the authorized task.

- Inspect the environment, base model/tokenizer revision, actual trainable parameters and memory limits. Choose full tuning or an adapter from measured constraints.
- Validate a small training/evaluation batch. If a longer pilot is justified, record the compute limit, stop condition and task baseline through the existing research-lab workflow.
- Preserve base and adapter identities, tokenizer/chat-template changes, training configuration and checkpoint paths. Reload the saved result and evaluate the same held-out task; a saved adapter directory alone is not a complete deployable model.
- Compare task quality, output validity and relevant regressions. Training loss is a diagnostic rather than acceptance.

The inspected [Hugging Face training skill](https://github.com/huggingface/skills/blob/main/skills/trl-training/SKILL.md) contains useful schema and trainer distinctions. Its repository, TRL, Transformers and PEFT use Apache-2.0; weights and datasets may differ. Do not inherit provider-specific directives for immediate cloud jobs, mandatory telemetry or Hub publication from other skill files. Local tools and the user's authorized persistence destination remain valid.
