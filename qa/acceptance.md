# Browser acceptance record

Windows · Edge 159.0.4402.55 · local production build · isolated disposable SQLite database

- Study preview loads with network access limited to loopback.
- Dataset search found one FLIR0730 frame. Thermal analysis showed Warning and 73.20 degrees Celsius. Inspection PDF downloaded.
- Embedded FLIR upload with center third selected showed Normal and 39.63 degrees Celsius.
- Started and stopped the recorded study. Session CSV contained at least three readings from one session.
- Acknowledged the warning in the alert log.
- Fault Lab switched to errors only, displayed a missed classification, four scores and the contribution map.
- All five views fit the 390 pixel mobile viewport without document-level horizontal scrolling.
- No external page requests, HTTP failures or uncaught browser errors occurred.

This run excluded physical camera and audible sound verification. It evaluates software behavior only.

## Reproduce

After setup, keep the app virtual environment in .venv. In a separate Python environment install playwright==1.66.0 and use an installed Microsoft Edge browser. Run python qa/browser.py from the project root. The script starts its own server on port 8796 and rewrites this record and three screenshots. Set THERMAL_QA_PORT to use a different free port.
