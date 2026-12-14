# Thermal image library

Open [the healthy bearing example](HML%20-%20Healthy%20-%20Medium%20load/Thermal%20images/FLIR0730.jpg), [the corroded bearing example](CML%20-%20Corroded%20-%20Medium%20load/Thermal%20images/FLIR0510.jpg) or [a medium-load playback](Videos/CML.mp4). The extracted images and temperature grids work offline.

## Six bearing study groups

Each group contains original JPEGs under **Thermal images** and corresponding CSVs under **Celsius grids**. The filenames match. [index.csv](index.csv) links the files, labels, whole-frame measurements and archive paths.

| Code | Bearing | Load | Frames | Original FLIR numbers | Video |
|---|---|---|---:|---|---|
| HNL | Healthy | None | 90 | 0599–0688 | [45 s](Videos/HNL.mp4) |
| HML | Healthy | Medium | 82 | 0689–0770 | [41 s](Videos/HML.mp4) |
| HFL | Healthy | Full | 112 | 0771–0882 | [56 s](Videos/HFL.mp4) |
| CNL | Corroded | None | 76 | 0395–0470 | [38 s](Videos/CNL.mp4) |
| CML | Corroded | Medium | 79 | 0471–0549 | [39.5 s](Videos/CML.mp4) |
| CFL | Corroded | Full | 49 | 0550–0598 | [24.5 s](Videos/CFL.mp4) |

All 488 images came from the same published collection. The six MP4 files are H.264 slideshows generated from the original rendered images in filename order at two frames per second. Playback speed is artificial. Avoid using these files to calculate physical heating rates. For numeric analysis, open a CSV, select radiometric JPEG mode or replay the study grids directly. Video overlays, logos and palette choices affect apparent brightness.

## Reading temperatures

Each FLIR C5 image contains a 640 × 480 display image and embedded sensor data. The conversion uses flyr 5.1.0 with the recorded camera settings. Each 120-row × 160-column CSV contains estimated Celsius values, no header. Four decimal places retain conversion precision without claiming corresponding accuracy. The index gives whole-frame minimum, mean, maximum, contrast and the peak location. Coordinates start at zero from the upper left. Contrast equals the peak minus the 75th percentile. Zones are broad spatial descriptions and cannot confirm component identity.

Only two frames have a manually located camera reticle. The optional spot field uses the unrounded temperature at that approximate position. [Spot checks](../samples/FLIR.md) compare these values with the display. The healthy-bearing example has a 38.035 °C spot and a 73.20 °C peak elsewhere. The corroded-bearing example has a 38.494 °C spot and a 99.35 °C peak elsewhere. The scene peak can exceed a demonstration threshold regardless of bearing condition.

The study classifier trains on no-load and full-load images and holds out the medium-load group for demonstration. [The study report](../research.md) gives separate leave-one-load-out results and describes why a classifier can miss corrosion.

## Integrity and reproduction

From the project root, verify the original archive and all 983 indexed outputs in PowerShell.

~~~powershell
.venv\Scripts\python.exe datasets\prepare.py --check
.venv\Scripts\python.exe -m unittest test_dataset -v
~~~

To rebuild the six extracted groups, install FFmpeg with libx264 on PATH and run the following command. It overwrites generated files and the manifest. The provided files already work without FFmpeg. Different encoder versions can produce different video hashes.

~~~powershell
.venv\Scripts\python.exe datasets\prepare.py
~~~

The script verifies [ml/motor.zip](../ml/motor.zip) against SHA-256 c327b9fed107963e91318591d7ba84ead6d1e4966729b42c5870521c4055cda8. It checks each image and grid, decodes every video frame, and hashes all 488 JPEGs, 488 CSVs, six videos and the index. [SHA256SUMS.txt](SHA256SUMS.txt) covers these files only. Any additional datasets in separate folders have their own provenance and are excluded from the bearing study.

## Attribution

Vaishnavi V Kulkarni, Mayuri Kundu and J. B. Simha (2026), [Induction Motor-Thermal Images, version 2](https://doi.org/10.17632/pymtdhfzbj.2), Mendeley Data, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The JPEGs are unchanged. ThermoGuard reorganizes the folders and derives the Celsius grids, index, false-colour previews and timed video sequences. Preserve this credit with redistributed material.
