# Vision data and geometry

Use this for loaders, format conversion, annotation repair, augmentation or split changes. Begin with a few representative original files, including unusual dimensions, empty annotations and the cases implicated by the failure.

## Inspect the boundary, not just the array shape

Decode using the real pipeline. Check channel order, pixel range, orientation, image dimensions and treatment of alpha or grayscale data. Confirm when orientation correction, resizing, cropping or padding occurs relative to label loading.

Document each annotation representation: pixel or normalized coordinates; XYXY or XYWH boxes; class IDs and names; per-instance versus semantic masks. Validate bounds, nonempty box area, target count and mask dimensions. Inspect background, ignore/crowd labels and empty-image conventions in the chosen evaluator.

For the [torchvision detection interface](https://docs.pytorch.org/tutorials/intermediate/torchvision_tutorial.html), boxes use pixel XYXY and class zero denotes background. This is a backend contract, not a rule for every annotation format. Check mappings when importing zero-based labels.

Apply one compatible geometric transform to images, boxes and masks. After a flip, crop or letterbox, inspect overlays and verify the inverse mapping used to return predictions to original-image coordinates. Preserve discrete class IDs when resampling label masks; probability maps have different interpolation semantics. A small round-trip export/import should retain IDs, classes and geometry within documented tolerances.

## Split by the claim being made

Use source, video, subject, capture session or other dependent groups when the target is generalization to new groups. Keep augmented variants associated with their original sample. For a future-data claim, preserve the relevant time boundary. Do not impose a new-subject split on a task intentionally predicting additional observations for known subjects; make that narrower claim explicit.

Exact hashes, source IDs and visual/embedding similarity provide complementary evidence. Review proposed near-duplicate clusters before deleting or moving data. Preserve any remaining uncertainty about dependence instead of describing a heuristic threshold as a leakage guarantee.

## Optional tools

Use the existing torchvision loader and transforms when that is the project stack. Inspect its version and actual image/target output, then run a small training/inference batch before a longer experiment. The library is BSD-3-Clause; dataset and pretrained-weight terms remain separate.

[FiftyOne Brain](https://docs.voxel51.com/brain/) can review similarity-based leaks across split tags, a split field or explicit views. It fits larger collections where manual browsing is impractical. Reuse saved embeddings when appropriate, record their model/version and threshold, and inspect candidate pairs. The open-source package is Apache-2.0; running embeddings or its application adds runtime costs and dependencies.

[CVAT quality control](https://docs.cvat.ai/docs/qa-analytics/quality-control/) fits annotation creation and review. Use an existing installation, define the ontology and reviewed ground-truth examples, and round-trip a small export through the training loader. Preserve correction evidence and annotator ambiguity. CVAT's OSS repository is MIT-licensed; the inspected docs label immediate feedback and task quality metrics as Online/Enterprise features. Verify the actual installation before depending on those capabilities.
