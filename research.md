# Bearing classification study

## Research question

Can the intensity pattern near the right end of a motor distinguish the two labelled bearing conditions when the motor runs at a load excluded from training?

**Result** — Across three held-out loads, 394 of 488 frames were classified correctly. The detector missed every corroded bearing image in the no-load test. A healthy prediction cannot rule out a fault.

![Class recall by motor load](ml/recall.svg)

## Data and credit

Vaishnavi V Kulkarni, Mayuri Kundu and J. B. Simha (2026), [Induction Motor-Thermal Images, version 2](https://doi.org/10.17632/pymtdhfzbj.2), Mendeley Data. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [publisher record](https://data.mendeley.com/datasets/pymtdhfzbj/2) describes a FLIR C5 camera with a 160 × 120 thermal sensor. The distributed JPEGs render the scene at 640 × 480. The classifier uses the rendered image only. Its pixel values have no Celsius interpretation.

The downloaded archive in [ml/motor.zip](ml/motor.zip) matches the publisher's SHA-256 checksum. [Training code](ml/train.py) checks this before processing. The two examples are unchanged JPEGs renamed for the demonstration. The [contact sheet](ml/contact.jpg) is a resized collage of 24 study images. Region crops, feature vectors, numeric model weights and derived metrics were created for this project. Retain this credit with redistributed examples.

| Original filename | File for upload | Bearing label | Study load |
|---|---|---|---|
| HML/FLIR0730.jpg | [healthy.jpg](ml/examples/healthy.jpg) | Healthy | Medium |
| CML/FLIR0510.jpg | [corroded.jpg](ml/examples/corroded.jpg) | Corroded | Medium |

## Experimental design

1. Decode each JPEG with OpenCV. Confirm 488 distinct decoded frames and the six expected condition folders. The 284 healthy and 204 corroded images include many near-identical views.
2. Extract the right-side region from columns 336–503 and rows 120–311, using zero-based indices. Convert to grayscale, average into an 8-row by 7-column grid and exclude 16 cells near the reticle. Divide the 40 retained intensities by 255. The fixed crop removes the upper text and logo, but some framing and overlay effects can remain.
3. Fit L2-regularized logistic regression with balanced class weights, C = 1 and a 0.5 decision threshold. Each fold trains on two load levels and tests on the third. No random frame split is used. Each frame contributes one out-of-fold prediction.
4. As a check for confounding, repeat with 40 intensity cells from columns 0–71 on the left side of the scene. This excludes the targeted right-hand region.
5. For the application, export the model trained on the 327 no-load and full-load frames. Both demonstration images come from the 161 withheld medium-load frames. The example selection uses the midpoint of the sorted filenames in each class.

## Findings

| Held-out load | Healthy correct | False alarms | Corroded correct | Missed faults | Accuracy | Balanced accuracy |
|---|---:|---:|---:|---:|---:|---:|
| No load | 89 | 1 | 0 | 76 | 53.6% | 49.4% |
| Medium | 80 | 2 | 76 | 3 | 96.9% | 96.9% |
| Full | 107 | 5 | 42 | 7 | 92.5% | 90.6% |
| Pooled | 276 | 8 | 118 | 86 | 80.7% | 77.5% |

Pooled corrosion precision was 93.7%, recall 57.8% and F1 71.5%. The false alarm rate among healthy frames was 8/284 or 2.8%. These are per-frame results. They do not measure alert frequency per operating hour. Balanced accuracy is the average of the two class recalls, calculated from the pooled confusion matrix.

The left-margin control reached 68.1% balanced accuracy. Scene framing and the appearance of the apparatus vary with condition, as visible in the contact sheet. Some discrimination may come from these differences or from overall heating. The study cannot establish that the model recognized bearing damage itself. Camera setup and motor identity were not independently held out. The crop was chosen after inspecting the dataset, so the results are exploratory.

Inspect [full metrics](ml/metrics.json) and [individual predictions](ml/predictions.csv). A 1 in the prediction columns means the model selected the corroded class.

## What the app can infer

The [runtime classifier](ml/__init__.py) requires an 8-bit, three-channel, 640 × 480 BGR still and a similar logo at the expected location. All 161 medium-load frames passed this format check. It does not confirm the camera, motor type or viewpoint. An unrelated image with a similar overlay could pass. Treat the output as a comparison with this study only. The score is the fitted logistic model's larger class score, with no independent calibration. No output should be used to clear a machine for service.

This project has no validated classifier for winding faults, overload, fan failure or misalignment. A flagged region in the visual analyzer is a separate observation. Bright text, reflections, false color palettes and auto-ranging can change the apparent brightest area. The alert engine and classifier require separate validation.

## Reproduction

Use the project Python environment from the repository root. The recorded run used Python 3.10, NumPy 1.26.4, OpenCV 4.10.0 and scikit-learn 1.7.2. Training can reuse the included archive or download the verified version if absent.

~~~powershell
python -m pip install scikit-learn==1.7.2
python -m ml.train
python -m ml.chart
python -m unittest ml.test_model
~~~

Training regenerates the weights, two examples, metrics and prediction log. Restart the application after retraining to reload cached weights. No scikit-learn installation is needed for inference.

## Next validation experiment

Collect repeated runs across independent motor IDs with the same framing, palette, emissivity configuration and load levels for both bearing classes. Record ambient conditions, run ID, elapsed time, load, measured temperature and independently verified bearing condition. Reserve complete unseen motors and recording days for final testing. Evaluate performance separately at each load and report the number of missed faults. Compare registered component temperatures with the rendered-image baseline. Tune thresholds on separate development runs.

## Further reading and extension datasets

- [Kulkarni, Kundu and Simha, 2025](https://doi.org/10.22266/ijies2025.0630.39) is the study linked by the dataset authors. The experiment here uses a separate protocol.
- [Najafi, Baleghi and Mirimani, 2023](https://data.mendeley.com/datasets/m4sbt8hbvk/3) provide thermal images for additional motor fault conditions and annotations. This is a candidate for separate evaluation of component localization.
- [Squirrel-Cage Induction Motor Fault Diagnosis Dataset](https://zenodo.org/records/8203070) and its [research repository](https://github.com/MatPiech/motor-fault-diagnosis) provide a possible extension to rotor faults. Their data were excluded from the results above.
