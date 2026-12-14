# ThermoGuard

**Thermal monitoring for induction motors, from frame to inspection record.**

ThermoGuard is an offline Windows application for reviewing motor thermography. Explore real FLIR recordings, inspect a hotspot, compare the temperature across regions, and export an inspection report. A separate Fault Lab shows how two experimental classifiers perform on held-out study data.

**[Open the live demo](https://dhruvnub.github.io/thermoguard/)** · [Run locally](#run-on-windows) · [Try the demo](#try-the-demo) · [Explore the datasets](datasets/README.md) · [Mock 2 PowerPoint](docs/ThermoGuard-Mock-2-Standard.pptx)

![ThermoGuard dashboard displaying a real FLIR study with a thermal preview, measured peak and temperature trend](qa/monitor.png)

## Browser demo

The [online demo](https://dhruvnub.github.io/thermoguard/) replays real FLIR sensor grids, lets you adjust alert thresholds and inspection region, and downloads the selected grid as CSV. Use the Windows app for camera input, file uploads, Fault Lab models, session history, and PDF reports.

## Try the Windows app

| Try this | What you will see |
| --- | --- |
| **Import file → Extract Celsius data from a FLIR JPEG** | The [healthy bearing sample](samples/test-normal-radiometric.jpg) gives **35.12 °C · Normal**. The [corroded bearing sample](samples/test-corroded-radiometric.jpg) gives **99.35 °C · Critical** with the default limits and full-frame region. |
| **Examples → Localized heat** | A simulated hot spot triggers a Critical alert. Open **Alerts** to acknowledge it and **History** to export the session. |
| **Dataset → Replay group** | Real FLIR frames play in sequence, with a temperature trend reconstructed from the embedded grids. Replay timing is for demonstration. |
| **Camera** | View a compatible USB video feed. A standard webcam gives a live preview and visual contrast. Celsius streaming needs a radiometric source that provides temperature grids. |

The number printed on a FLIR image is the **crosshair reading**. ThermoGuard's **frame peak** is the highest reading anywhere in the selected region. The camera can rescale its colours between photos.

## Fault Lab

Browse original study frames, inspect per-class scores and the contribution overlay, or filter to cases the model missed.

![Fault Lab showing a held-out prediction, class scores and thermal image](qa/fault-lab.png)

| Study | Data | Observed performance |
| --- | --- | --- |
| [FLIR bearing study](datasets/README.md) | 488 original JPEGs, Celsius grids and six replay videos | **80.7%** accuracy across held-out loads. All 76 no-load corrosion cases were missed. |
| [BNUT motor study](datasets/BNUT/README.md) | 369 images from 11 conditions, grouped into four classes | **89.6%** balanced accuracy and **73.4%** ordinary accuracy. The model labeled 95 winding-fault frames as healthy. |

Model results are experimental and depend on the study setup. Physical thermal-camera accuracy, audible alerts and performance on independent motors remain unverified.

## Run on Windows

Use **64-bit Python 3.10 or 3.11**. Clone or download the full repository and double-click `start.bat`. Open [the local dashboard](http://127.0.0.1:8766/) if it does not open automatically.

First setup downloads the Python dependencies. The app works offline afterward. The compiled React frontend is included, so Node is only needed to rebuild it.

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
.venv\Scripts\python.exe -m unittest discover -v
```

## How it works

| Layer | Implementation |
| --- | --- |
| Interface | React, TypeScript, Vite, and React Bits motion with reduced-motion support |
| Data and analysis | FastAPI, OpenCV, NumPy and Flyr for compatible radiometric JPEGs |
| Models | Local scikit-learn logistic regression with reproducible [FLIR](ml/train.py) and [BNUT](ml/train_bnut.py) training |
| Storage and output | SQLite sessions and alerts, downloadable CSV logs and PDF inspection reports |

The evidence includes [29 automated tests and eight browser checks](qa/acceptance.md). For the academic review, see the [design and testing dossier](docs/review/Mock-2-dossier.pdf), [PowerPoint](docs/ThermoGuard-Mock-2-Standard.pptx), and [project report](docs/ThermoGuard.pdf).

## Data credits

The original FLIR and BNUT studies are distributed under CC BY 4.0. The dataset guides document the original files, converted grids, derived outputs, and research citations. [FLIR study](https://doi.org/10.17632/pymtdhfzbj.2) · [BNUT study](https://doi.org/10.17632/m4sbt8hbvk.3) · [BNUT paper](https://doi.org/10.1109/ICSPIS51611.2020.9349599)

