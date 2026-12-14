"""Loopback-only launcher for the Windows review build."""
import argparse
import json
import socket
import threading
import webbrowser
import uvicorn
from pathlib import Path
from urllib.request import urlopen
import time
import os

ROOT=Path(__file__).resolve().parent
URL="http://127.0.0.1:8766/"

def healthy():
    try:
        with urlopen(URL+"api/health",timeout=1) as response:
            return json.load(response).get("service")=="ThermoGuard"
    except (OSError,ValueError,AttributeError):
        return False

def open_browser():
    for _ in range(80):
        if healthy():
            webbrowser.open(URL)
            return
        time.sleep(.25)

if __name__=="__main__":
    os.chdir(ROOT)
    parser=argparse.ArgumentParser()
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args()
    for required in ["frontend/dist/index.html","datasets/index.csv","datasets/BNUT/benchmark.json","ml/bearing.npz","ml/bnut.npz"]:
        if not (ROOT/required).is_file():
            raise SystemExit("Missing "+required+". Extract the full release folder before starting.")
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1",8766))==0:
            if healthy():
                print("ThermoGuard is already running on "+URL)
                if not args.no_browser:webbrowser.open(URL)
                raise SystemExit(0)
            raise SystemExit("Port 8766 is in use. Close the other local server and try again.")
    if not args.no_browser:
        threading.Thread(target=open_browser,daemon=True).start()
    uvicorn.run("app:app",host="127.0.0.1",port=8766,access_log=False,workers=1)

