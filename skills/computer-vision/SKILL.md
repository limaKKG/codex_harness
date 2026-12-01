---
name: computer-vision
description: Build, debug and evaluate image or video model pipelines, datasets, annotations and preprocessing for classification, detection and segmentation. Use for vision engineering rather than image generation or interface design.
---

# Computer vision

Start from the actual images, labels and predictions. Reuse the project's loader, model and evaluator before introducing another stack. The native builder owns implementation; use the scientist and research-lab for a bounded experimental question, and give the reviewer rendered examples as well as metrics.

## Define the data and geometry contract

Identify the prediction task, class ontology, intended deployment population and independent sampling unit. A new-video claim needs a different split from predictions on more frames of a known video. Inspect original source, subject, capture session and augmentation relationships before assigning samples to splits.

Read [data and geometry](references/data-and-geometry.md) when changing loaders, annotation formats, augmentation or dataset composition. Validate actual decoded dimensions, channel/color conventions, orientation, coordinate units, box order, class IDs and mask semantics. Apply compatible transforms to images and their targets. Render representative overlays before and after the transformation; successful tensor construction does not establish correct geometry.

Investigate duplicate and near-duplicate candidates across splits, while preserving the original grouping information. Similarity tools can reveal possible leaks but cannot certify independence. [Leakage research](https://www.cell.com/patterns/fulltext/S2666-3899(23)00159-9) explains why repeated units and a mismatched evaluation population can invalidate a performance claim.

## Diagnose data, optimization and model errors separately

Use a compatible project or pretrained baseline. A small forward pass can establish the actual data/model boundary. When useful and authorized, a tiny-batch overfit probe helps distinguish pipeline defects from insufficient capacity; it does not estimate generalization. Check loss components and outputs before scaling training.

Read [evaluation](references/evaluation.md) for model comparisons and error analysis. Keep the evaluation population, preprocessing, confidence thresholds and matching protocol fixed. Inspect concrete false positives, false negatives, localization errors and annotation disagreements before choosing more training, a new architecture or annotation repair.

Use optional dataset and annotation tools only when their capabilities solve a demonstrated need. A small overlay export can be enough; larger review tasks may benefit from FiftyOne or an existing CVAT workflow. Their hosted and enterprise features are not automatically available in local open-source installations.

## Deliver inspectable evidence

Preserve sample IDs, source data and split manifests, model revision, transforms and evaluation configuration. Provide inspected overlays, per-class and relevant source/size/condition slices, aggregate results and examples supporting the diagnosis. Record annotation fixes with their rationale and re-evaluate the affected comparison.

For loader or annotation work, name the validated coordinate conventions, class mappings, background and ignore-label behavior in the handoff, with evidence references and any unverified assumptions.

State separately what passed schema checks, what was visually inspected, what training or inference actually ran, and what deployment behavior was observed. Deliver the candidate and reproducible evidence within the authorized compute and artifact scope; a completed training process alone is not acceptance.
