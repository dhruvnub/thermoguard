"""Run once per checkout and after a requirements change. Never contacts PyPI on a ready install."""
from pathlib import Path
import sys,subprocess,hashlib,venv,struct
root=Path(__file__).resolve().parent
env=root/".venv"
python=env/"Scripts"/"python.exe"
marker=env/"install.sha256"
req=root/"requirements.lock"
def ready():
    if sys.version_info[:2] not in ((3,10),(3,11)) or struct.calcsize('P')!=8:
        raise SystemExit("Please install Python 3.10 or 3.11 (64-bit).")
    if not python.exists():
        venv.EnvBuilder(with_pip=True).create(env)
    stamp=hashlib.sha256(req.read_bytes()).hexdigest()
    if marker.exists() and marker.read_text().strip()==stamp:
        return
    print("Checking the local Python environment...",flush=True)
    cmd=[str(python),"-m","pip","--disable-pip-version-check"]
    deps=["install","-r",str(req)]
    if subprocess.run(cmd+deps+["--no-index"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
        subprocess.run(cmd+deps,check=True)
    subprocess.run(cmd+["check"],check=True)
    marker.write_text(stamp)
if __name__=="__main__":ready()

