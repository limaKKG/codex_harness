---
name: nlp-engineering
description: Build, diagnose and evaluate NLP and LLM pipelines, including retrieval, reranking, extraction, classification and model adaptation. Use when text data, model behavior or evaluation quality needs engineering work.
---

# NLP engineering

Use the project's existing model stack and evaluation artifacts. Keep implementation with the native builder, involve the scientist through research-lab when a controlled experiment must resolve uncertainty, and give the reviewer the actual inputs, outputs and metric computation. A new framework or hosted training job is not a prerequisite.

## Establish the task and data boundary

State what the system must produce, what information is available at prediction time, the intended population and the cost of important errors. Select a baseline and a task metric before changing the model. Classification, retrieval relevance, grounded answers and instruction-following require different evidence.

Inspect dataset identity, labels, language/domain coverage and the unit that should generalize: documents, conversations, entities, users, sources or time. Split on the dependence structure relevant to that claim. Fit preprocessing and tune decisions using training/validation data; reserve the final evaluation population. [Leakage can arise throughout preprocessing and evaluation](https://www.cell.com/patterns/fulltext/S2666-3899(23)00159-9), including repeated units and unavailable-at-inference features.

## Diagnose the failing stage

Trace a representative failure from input through intermediate outputs to the final score. Choose the reference that matches the work:

- For missing evidence, search relevance, chunking or reranking, read [retrieval](references/retrieval.md). Measure candidate coverage before changing the generator.
- For supervised adaptation, preference learning or training-data defects, read [adaptation](references/adaptation.md). Inspect the actual tokenized examples and loss masks before scaling.
- For model comparison, scoring defects or benchmark claims, read [evaluation](references/evaluation.md). Freeze prompts, decoding, extraction and evaluator versions.

Choose the smallest change that addresses the observed cause. Retrieval may supply changing facts; adaptation may teach a repeated output behavior. Neither is automatically the right answer to every poor response. Preserve the existing useful baseline and verify the chosen change on the same task.

## Make the outcome reviewable

Bind results to data/split, corpus/index, model/tokenizer/adapters, prompt template and code revisions. Save representative inputs, intermediate retrieval results where relevant, raw predictions, scoring configuration and failed cases. Report slice outcomes and uncertainty when variation could change the decision.

For comparisons and release decisions, report task quality alongside measured resource use or cost and latency under a stated workload. Mark unavailable measurements explicitly and use the task's stated limits.

For training changes, confirm the supervision contract, pilot behavior and checkpoint reload before claiming a deployable improvement. For retrieval changes, separate candidate recall, ranking and final-answer quality. A lower training loss or a limited smoke evaluation does not establish a better held-out system.

Return the measured comparison, exact artifact locations, unresolved data or evaluation limits and the next justified action. Use authorized compute and persistence destinations; tool recipes do not authorize a paid job, model upload or new experiment service.
