# Retrieval and reranking

Use this reference when evidence retrieval is part of the task. Preserve the corpus snapshot, document and chunk IDs, query population, relevance judgments, metadata filters and index configuration. Record the embedding model, preprocessing, similarity function and candidate count so a result can be reproduced.

## Locate the failure

Inspect failures as query → eligible corpus → retrieved candidates → reranked candidates → answer. Distinguish an absent document, an excluded document, a missing candidate, poor ranking and an answer that ignores available evidence. If a known relevant passage is supplied as a diagnostic, label that as an oracle-context probe; it does not measure the deployed retriever.

A reranker can reorder only its input candidates. Inspect Recall@k at the candidate boundary before tuning the cross-encoder or generator. Then compare ranking quality, such as nDCG@k or MRR, at the same candidate budget. Report the final answer's correctness and evidence support separately. A high retrieval score does not establish that the answer used its sources correctly.

Use the current retriever and a cheap lexical baseline where feasible. Compare the same queries and corpus under fixed filters. Inspect failure slices such as rare terms, identifiers, language, document age, long questions and unanswerable queries. Check whether chunk boundaries remove the evidence needed to answer, whether overlap creates redundant results, and whether document deduplication changes the usable context.

Do not turn every unjudged document into a verified negative. Record judgment coverage and the source of relevance labels. Choose a practical candidate count using quality and latency together, rather than a leaderboard average from another domain.

## Optional BEIR recipe

[BEIR](https://github.com/beir-cellar/beir) fits retrieval comparisons with a defined corpus, queries and relevance judgments. It does not require replacing the application's RAG framework.

1. Inspect the installed package and the project's existing data adapter. Preserve stable IDs and an explicit split when mapping to corpus, queries and qrels.
2. Run the existing retriever through an adapter or import its saved rankings. Preserve the runfile so a reviewer can recompute metrics without repeating model inference.
3. Compute candidate recall and appropriate ranking metrics over the same query population. Save per-query outcomes and examples behind the aggregate.
4. Re-run the affected end-to-end answer cases using the candidate retriever and the same generator configuration.

Evidence should include corpus/index identity, query/qrels digests, retrieval settings, saved rankings, metrics and failure examples. Public benchmark scores are supporting context; task acceptance requires relevant data.

BEIR's repository is Apache-2.0, while each dataset and model has its own terms. Its README explicitly does not grant blanket dataset rights or guarantee dataset quality. The repository was not archived in the December 2026 metadata check, but its last push was October 2025; check compatibility before selecting it. These instructions are original synthesis, not copied upstream prompts.
