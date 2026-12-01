# Reproducible ML delivery

Use this when another run or reviewer must recover the inputs and explain a result. Start with the project's existing manifest and experiment system. Record code revision, environment, data/split identity, preprocessing, model/tokenizer/adapters, configuration, seed policy, commands and output locations. Large data outside Git needs its own digest or version and a recoverable location.

A manifest cannot establish a valid evaluation by itself. [Leakage research](https://www.cell.com/patterns/fulltext/S2666-3899(23)00159-9) distinguishes clean preprocessing/split separation, legitimate prediction-time features and a test population that supports the intended claim. Check these arguments before treating reproducible code as a reproducible conclusion.

## Optional DVC recipe

[DVC's pipeline guide](https://dvc.org/doc/start/data-pipelines/data-pipelines) fits projects needing explicit data dependencies, parameters, outputs and cached stage replay. Reuse an existing pipeline before adding another workflow.

Inspect dvc.yaml and dvc.lock, including code files that affect each stage and external dependencies. Confirm that required data and artifacts remain accessible. Record the state of declared dependencies and parameters, then run the authorized pipeline or inspect its existing result.

Distinguish executed stages from unchanged stages and reused run-cache outputs. A successful dvc repro may reuse previous results; label that correctly. Independent reproduction requires the appropriate fresh execution or recomputation for the claim, not merely a green cache replay. Undeclared dependencies and unavailable external data remain limitations.

The canonical [DVC repository](https://github.com/treeverse/dvc) resolves from the older iterative/dvc name and is Apache-2.0. Remote stores and dataset terms are separate; inspecting a pipeline does not require uploading data.

## Optional MLflow recipe

[MLflow tracking](https://mlflow.org/docs/latest/ml/tracking/) fits an existing run/model record system or a demonstrated need for its artifact integration. Link native task and experiment IDs to MLflow run, model and dataset records.

Check the configured backend and artifact stores, then preserve parameters, metrics, model artifacts and dataset references needed to explain the comparison. Confirm that the artifact can be loaded with its preprocessing and expected dependencies. A dataset reference is not automatically a durable copy of its contents.

The documentation allows local logging without a tracking server. Do not introduce a server, cloud store or automatic upload when the task only needs local artifacts. MLflow is Apache-2.0; framework serialization, remote access and model/data licensing retain their own constraints.

## Report reproduction honestly

Use research-lab and its existing native scientist/OpenResearch workflow when an experimental hypothesis requires execution. Link external tool IDs into that record instead of creating parallel ownership.

State whether the evidence is newly executed, independently recomputed, loaded from a checkpoint, reused from a cache, or reviewed from source only. Preserve failures and resource limits. Deliver the exact candidate, artifact identities, measured comparison and remaining gaps so the reviewer can reproduce the relevant result.
