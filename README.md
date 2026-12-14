# ThermoGuard AI

A local classroom prototype for induction motor thermal fault detection. It combines thermal screening with an experimental bearing classifier. No camera, GPU, subscription or internet connection is required after installation.

## Start on Windows

1. Extract the full project folder. Install 64-bit Python 3.10 or 3.11 if needed. The project was tested on Windows with Python 3.10.
2. Double-click **start.bat**. First launch creates .venv and downloads requirements. Keep the terminal open.
3. Open http://127.0.0.1:8766/ if the browser does not appear. Press Ctrl+C in the terminal to stop. Use one server process per folder. Keep this local single-user server on loopback.
4. If installation is interrupted, run start.bat again. To refresh dependencies run `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

## Five-minute demonstration without a camera

1. Open **Examples**. Select **Normal operation** then **Localized heating**. These generated signals test the alert logic. Turn on sound before changing the source to hear subsequent alerts.
2. Under **Alert log**, acknowledge the new critical event. An acknowledgement records review. It does not change the sensor value.
3. Under **Examples**, open the two dataset frames. The model predicts bearing condition using a fixed crop of the display JPEG. A matching frame size and FLIR overlay are only format checks. The model has no verified transfer to new motors. Explain that it missed 76 of 76 no-load corrosion cases in the no-load fold.
4. Open the corresponding FLIR temperature grids. The same files contain separate 160 × 120 thermal measurements. The healthy sample reaches 73.20 °C elsewhere in the scene. A full-frame alert cannot identify a damaged bearing. See [spot checks](samples/FLIR.md).
5. Select a study group and click **Replay**. The system processes real radiometric images from the bundled archive in filename order at approximately two frames per second. The spacing is artificial. Do not infer physical heating rates. Stop to freeze the frame and download its inspection PDF. Export the full log from **History**.
6. Use **Analyze file** with ml/examples/corroded.jpg. Enable embedded Celsius mode for temperature analysis or leave it off for the classifier. A generic JPEG, PNG, BMP or video yields visual review only. CSV requires a rectangular grid of Celsius values, no headers. File limit is 250 MB. Video support depends on OpenCV codecs. Video screening samples about four frames per second and can miss short events.

## Optional camera

* For a USB thermal camera exposing a standard video stream, choose Camera and the device index. Use a white-hot palette and crop overlays where possible. Through this route even a radiometric camera provides brightness only. An ordinary webcam cannot sense temperature.
* For quantitative input, choose Camera then **Wait for radiometric HTTP stream**. The local endpoint POST /api/frame accepts a text/csv body of finite Celsius readings. The dashboard warns if no frame arrives for five seconds. A vendor SDK can export grids to a local file and replace it atomically. Run `.venv\Scripts\python.exe bridge.py --csv current.csv` in a second terminal. To check a single transmission use samples/flir_healthy.csv. Stop the bridge with Ctrl+C.
* An optional Windows DirectShow Y16 adapter is included. Run `.venv\Scripts\python.exe bridge.py --help`. Use the camera manufacturer's documented scale and offset only when the exact native 16-bit stream uses a linear Celsius conversion. Raw sensor counts or proprietary formats require a manufacturer SDK and correction. No specific physical camera has been tested. Confirm readings against a reference before laboratory use.

## Interpretation and controls

The gear sets illustrative limits of 70 °C warning, 90 °C critical and 20 °C spatial contrast. Set limits using the actual motor, load, ambient conditions and laboratory protocol. High contrast alone can trigger a warning. Spatial regions are relative to the image. Reflections, backgrounds, labels and single noisy pixels may dominate the peak. See [algorithm](ENGINE.md).

Visual alerts mean manual review. They use a possible-corrosion prediction on compatible stills or the brightness contrast limit on generic visual input. Alerts are created on entry or severity change and once per new source if active. Sound requires browser support. History and alerts display up to 100 recent entries each. SQLite thermoguard.db stores readings and settings locally, without image archives. The latest frame remains in memory until replaced or the server closes. CSV timestamps use UTC. Data grows while monitoring, so stop after a demonstration.

This prototype cannot certify healthy operation, identify every component, perform automatic protection or predict remaining life. Use supervised laboratory equipment only. Hardware accuracy, alarm performance on independent motors and continuous deployment require separate validation.

## Verification and academic files

Run commands in the project folder after launching once.

~~~powershell
.venv\Scripts\python.exe -m unittest discover -v
.venv\Scripts\python.exe -m ml.train
.venv\Scripts\python.exe -m ml.chart
.venv\Scripts\python.exe samples/extract_flir.py
.venv\Scripts\python.exe docs/build_report.py
~~~

Retraining replaces the model and study outputs. Restart the server afterwards. Rebuilding the report replaces the PDF, so save your filled cover under a new filename. The report uses Windows Calibri if present. See [research methods and attribution](research.md), [predictions](ml/predictions.csv), [report](docs/ThermoGuard.pdf) and [PowerPoint](docs/Mock-2.pptx).

Data credit goes to Vaishnavi V Kulkarni, Mayuri Kundu and J. B. Simha, [Induction Motor-Thermal Images v2](https://doi.org/10.17632/pymtdhfzbj.2), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep these credits when redistributing. The archive is original. CSV conversions, plots, model and overlays are derived outputs.


## Mock 2 and dataset locations

- Open docs/Mock-2.pptx for the review deck and notes.
- Open docs/review/Mock-2-dossier.pdf for architecture, test evidence, rubric mapping and fillable solo-contribution fields.
- Open datasets/README.md for 488 original FLIR JPEGs, 488 Celsius grids and six MP4s. The six condition folders are already extracted.
- Open datasets/BNUT/README.md for 369 original motor images in 11 condition folders and the separate four-class benchmark.
- Open qa/acceptance.md for browser verification. The production React bundle ships in frontend/dist. Node is only required to rebuild it.

Initial setup requires Python and internet for dependencies. The installed app runs offline at http://127.0.0.1:8766. Use the React Examples menu for study replay and the Fault lab tab for the second dataset.
