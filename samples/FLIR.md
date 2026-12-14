# Radiometric samples from the FLIR C5

The two 120-row by 160-column grids store estimated surface temperatures in °C. They come from the separate radiometric payload inside the original JPEGs. Decoding the rendered 640 × 480 picture alone gives only display colours.

## Origin and licence

Vaishnavi V Kulkarni, Mayuri Kundu and J. B. Simha (2026). [Induction Motor-Thermal Images, version 2](https://doi.org/10.17632/pymtdhfzbj.2), Mendeley Data, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). These CSV derivatives convert the embedded thermal measurements into Celsius without spatial cropping or resampling. Retain this credit.

| CSV | Original | Display spot | Grid spot (x, y) | Converted spot | Frame peak |
|---|---|---:|---|---:|---:|
| flir_healthy.csv | HML/FLIR0730.jpg | 38.0 °C | (114, 54) | 38.035 °C | 73.20 °C |
| flir_corroded.csv | CML/FLIR0510.jpg | 38.6 °C | (113, 50) | 38.494 °C | 99.35 °C |

The 4:1 scale maps the displayed reticle centres approximately to these zero-based grid locations. The discrepancies are under 0.11 °C. This compares two readings from the same sensor and cannot establish calibration accuracy. Four decimal places in the CSV preserve conversion detail only.

Both frames peak at the far right, beyond the marked housing spot. The healthy-bearing frame triggers a Warning at the demonstration limits. The corroded-bearing frame triggers Critical. These states describe the complete scene. Avoid attributing either peak to the bearing without independently locating that component.

## Camera assumptions and reproduction

Both recordings specify emissivity 0.95, distance 1 m, relative humidity 50%, atmospheric temperature 20 °C, reflected apparent temperature 20 °C, window temperature 20 °C and window transmission 1.0. These are stored camera inputs. The actual laboratory conditions have not been verified.

To regenerate the CSV files from the project root in a separate Python environment, run the following commands. The converter prints the metadata including the embedded Planck coefficients. The dashboard can use the included CSV files without installing flyr.

```powershell
python -m pip install flyr==5.1.0
python samples/extract_flir.py
```
