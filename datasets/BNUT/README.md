# Fault Lab · 369 infrared study images

Open IR-Motor-bmp to inspect the original 11 condition folders. Noload corresponds to the healthy reference. Fan denotes cooling failure. Rotor-0 denotes a stuck rotor. The eight A, B and C combinations describe winding faults, pooled here as one family. See Readme_InductionMotor.pdf for equipment and experimental conditions. The 40 reference pairs in 40_GT_with_Refrences are an annotation subset, excluded from the model. The two .rar archives are original downloads. Each file was checked against the publisher's SHA-256 value.

## Attribution

Mohamad Najafi, Yasser Baleghi and Seyyed Mehdi Mirimani. [Thermal image of equipment (Induction Motor) + 40 Ground Truths added, v3](https://doi.org/10.17632/m4sbt8hbvk.3), 2023, Mendeley Data, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

M. Najafi, Y. Baleghi, S. A. Gholamian and S. Mehdi Mirimani. [Fault Diagnosis of Electrical Equipment through Thermal Imaging and Interpretable Machine Learning Applied on a Newly-introduced Dataset](https://doi.org/10.1109/ICSPIS51611.2020.9349599), ICSPIS, 2020, pp. 1–7. The trained weights, model scores and contribution overlays are new derivatives. Retain both citations.

## How the benchmark works

The exported BMP files are 320 × 240 false-colour images. They carry no calibrated Celsius grid. Each image yields 16 × 12 × 3 normalized colour features from rows 42–221 and columns 45–284. The model is a class-weighted multinomial logistic regression with C = 0.25. For each original folder, images sorted by the numeric filename form four contiguous blocks. Each model excludes the matching block from every folder, the two neighbours around each block and any identical decoded frames. 152.bmp and 153.bmp in A30 match exactly and share one fold. The app checks the decoded pixel hash and chooses the model that did not train on that block. Other uploads are rejected. The index maps hashes to folds. Neither folder labels nor filenames are input features.

Open Fault lab to inspect per-frame model scores and the matrix of errors. The overlay compares the top two logits. Each cell displays the signed sum of colour features multiplied by the difference of the two class weights. Brightness of the overlay is relative to the largest absolute cell contribution. The class intercept is excluded. The map cannot localize actual damage.

| Reference | Healthy | Fan | Rotor | Winding |
| --- | ---: | ---: | ---: | ---: |
| Healthy | 23 | 0 | 0 | 2 |
| Fan | 0 | 28 | 0 | 0 |
| Rotor | 0 | 0 | 30 | 0 |
| Winding | 95 | 0 | 1 | 190 |

271 of 369 frames were classified correctly. Balanced accuracy was 89.6%, macro F1 was 77.5% and ordinary accuracy was 73.4%. A constant winding prediction achieved 77.5% ordinary accuracy but only 25% balanced accuracy. The model misses many winding faults. Shared backgrounds, camera framing and related frames within a session may explain the apparent performance. The split cannot demonstrate reliability on a new motor. No numerical result combines the two camera studies.

## Reproduction

From the project root after setup, run `.venv\Scripts\python.exe -m ml.train_bnut`, restart the server and run `.venv\Scripts\python.exe -m unittest test_lab`. The index benchmark.json contains source paths, labels, fold assignments, hashes, predictions, support and metrics. The app uses ml/bnut.npz. Original files are already included. Optional source restoration uses Python requests with datasets/BNUT/download.py, followed by npm ci in tools and node tools/unpack.cjs from the root.
