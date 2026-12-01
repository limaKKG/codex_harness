# Vision evaluation and error analysis

Use this for a model comparison or a diagnosis of deployment failures. Preserve the same image population, annotation revision, preprocessing and evaluator settings for baseline and candidate. Record missing or failed predictions; they must not silently disappear from the reported denominator.

## Select evidence by task

For classification, inspect class imbalance, confusion pairs, per-class precision/recall and calibration or operating thresholds when decisions depend on probabilities. Include relevant negative examples.

For detection, separate missed objects, incorrect classes, duplicate detections and poor localization. Record IoU matching, confidence filtering, maximum detections and ignore/crowd behavior. For segmentation, inspect small objects, boundaries, rare classes and empty masks alongside aggregate overlap metrics. A good overall score can hide the class or capture condition driving the user's problem.

Choose thresholds on validation data using the actual error cost. Freeze them for the final comparison. If a threshold sweep is itself the evaluation artifact, identify it as such rather than presenting the best test-set point as an independently selected operating point.

Inspect representative errors as overlays tied to sample IDs. Include ordinary cases as well as extreme ones, and distinguish a model mistake from incorrect or ambiguous ground truth. If annotation repair changes the evaluation target, preserve the prior annotation revision and evaluate both models against the same repaired target.

## Optional FiftyOne recipe

[FiftyOne's detection workflow](https://docs.voxel51.com/tutorials/evaluate_detections.html) is useful when sample-level and object-level inspection needs more than exported overlays. It evaluates named predictions against ground truth and can attach true/false-positive, false-negative and matched-IoU records.

Load existing predictions with stable IDs and confirm their coordinate/class mapping. Select the intended dataset or view explicitly. Save its filters, evaluated count, confidence threshold and matching settings; evaluating only a high-confidence view changes the population or predictions.

Run the appropriate evaluator, preserve its result object/configuration, and inspect the errors behind important class, object-size, source and capture-condition slices. Export reviewable examples or a saved view and link them to the resulting metrics. Recompute the aggregate from retained results when practical.

FiftyOne's Apache-2.0 package is optional. Its UI or a large model-zoo download is not required merely to calculate a metric, and third-party datasets/weights retain their own terms. A similarity visualization does not establish model accuracy, while an mAP result does not establish annotation correctness.

Return an evidence-based choice: repair a particular label/transform issue, collect examples for a demonstrated coverage gap, adjust the operating point, or compare a model change. State which data and deployment conditions remain untested.
