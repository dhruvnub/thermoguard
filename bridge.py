"""Stream calibrated CSV exports or a documented linear Y16 camera to local ThermoGuard."""
import argparse
import io
from pathlib import Path
import time
from urllib.request import Request, urlopen
import numpy as np
import cv2

def send(grid):
    buffer = io.StringIO()
    np.savetxt(buffer, grid, delimiter=",", fmt="%.4f")
    request = Request("http://127.0.0.1:8766/api/frame",data=buffer.getvalue().encode(),
                      headers={"Content-Type":"text/csv"})
    with urlopen(request,timeout=4) as response:
        response.read()

def camera(args):
    if args.scale is None or args.offset is None:
        raise ValueError("Supply documented Celsius conversion --scale and --offset")
    cap=cv2.VideoCapture(args.index, cv2.CAP_DSHOW)
    try:
        cap.set(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc(*"Y16 "))
        cap.set(cv2.CAP_PROP_CONVERT_RGB,0)
        while True:
            ok,raw=cap.read()
            if not ok or raw.ndim!=2 or raw.dtype!=np.uint16:
                raise ValueError("Expected native 16-bit single-channel frames. Check vendor SDK.")
            yield raw.astype(float)*args.scale+args.offset
    finally:
        cap.release()

def watch(path):
    seen=None
    while True:
        if path.exists() and path.stat().st_mtime_ns!=seen:
            seen=path.stat().st_mtime_ns
            yield np.loadtxt(path,delimiter=",")
        time.sleep(.1)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--csv",type=Path,help="Celsius grid, replaced atomically by camera software")
    group.add_argument("--index",type=int)
    p.add_argument("--scale",type=float)
    p.add_argument("--offset",type=float)
    args=p.parse_args()
    for grid in (watch(args.csv) if args.csv else camera(args)):
        send(grid)
        print(grid.shape,round(float(np.max(grid)),2),"C")
        time.sleep(.25)

