# Frame screening

Run tests with `python -m unittest test_engine -v`. The demo is procedurally drawn. Its Gaussian hot patch is a test signal with no claim of physical accuracy.

* A 2D array is interpreted as Celsius. Supply calibrated surface temperatures only. The caller is responsible for units, range, emissivity and camera corrections. False-colour rendering uses an expanding range including 23 to 93 °C. Compare numerical peaks across frames.
* A BGR byte image yields relative grayscale intensity (OpenCV brightness scaled to 0–100). White-hot is the preferred palette. Crop out readouts, watermarks and bright backgrounds before generic visual screening. A bright pixel can be a label. The peak marker on a colour image does not provide a temperature. The ML study uses its own fixed crop on original unmodified frames.
* Contrast is the maximum pixel minus the 75th percentile of all pixels. It measures spatial contrast in one frame. The mean includes background. A single noisy pixel or a changing field of view may change the result. Flat fields have no unique peak.
* For Celsius matrices the first applicable rule wins: critical peak, warning peak, high contrast (Warning), else Normal. Each comparison uses >= before rounding. The example limits 90, 70 and 20 °C are arbitrary demonstration parameters. Visual frames receive Review.
* Regions are image coordinates. The upper and lower quarters take priority. The remaining pixels use left (<33%), centre and right (>67%) bands. A redrawn view or a different camera angle can change this assignment.
