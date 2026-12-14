"""Local single-process ThermoGuard server. Run with one Uvicorn worker."""
import csv
import io
import json
import logging
import os
import shutil
import sqlite3
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import cv2
import flyr
import numpy as np
from fastapi import Body, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

import dataset_api
import ml
from engine import analyze, demo
from inspection import render_inspection

ROOT = Path(__file__).resolve().parent
log = logging.getLogger("thermoguard")
lock = threading.RLock()
camera_lock = threading.Lock()
sensor_lock = threading.Lock()
MAX_CSV, MAX_IMAGE, MAX_VIDEO = 16_000_000, 32_000_000, 250_000_000


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Limits(BaseModel):
    warning: float = Field(70, ge=-100, le=999)
    critical: float = Field(90, ge=-100, le=1000)
    rise: float = Field(20, gt=0, le=1000)
    roi: Literal["full", "left", "center", "right"] = "full"


db = sqlite3.connect(os.getenv("THERMAL_DB", str(ROOT/"thermoguard.db")), check_same_thread=False)
db.executescript("""
PRAGMA journal_mode=WAL;
PRAGMA busy_timeout=5000;
CREATE TABLE IF NOT EXISTS readings(id INTEGER PRIMARY KEY, data TEXT, alert INTEGER, ack INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS sessions(
    id INTEGER PRIMARY KEY, source TEXT, started TEXT, ended TEXT,
    frames INTEGER DEFAULT 0, alerts INTEGER DEFAULT 0, peak REAL);
CREATE INDEX IF NOT EXISTS by_alert ON readings(alert,id);
""")
with db:
    if "session" not in [row[1] for row in db.execute("PRAGMA table_info(readings)")]:
        db.execute("ALTER TABLE readings ADD COLUMN session INTEGER")
    db.execute("CREATE INDEX IF NOT EXISTS by_session ON readings(session,id)")
    # Close sessions left open by a prior interrupted server. Preserve older ungrouped rows.
    db.execute("UPDATE sessions SET ended=? WHERE ended IS NULL", (now(),))
stored = db.execute("SELECT data FROM config WHERE id=1").fetchone()
settings = (Limits.model_validate_json(stored[0]) if stored else Limits()).model_dump()
latest = None
running = live = False
error = ""
last_frame = 0
session_id = None
cancel = threading.Event()
threads = set()


def finish(token):
    global running, live, session_id
    with lock, db:
        if token is cancel:
            token.set()
            if session_id is not None:
                db.execute("UPDATE sessions SET ended=? WHERE id=?", (now(), session_id))
            session_id = None
            running = live = False


def begin(source, active=False, stream=False):
    global running, error, live, last_frame, session_id, cancel, latest
    with lock:
        finish(cancel)
        with db:
            session_id = db.execute("INSERT INTO sessions(source,started) VALUES (?,?)",
                                    (source, now())).lastrowid
        running, error, live, last_frame = active, "", stream, 0
        latest = None
        cancel = threading.Event()
        return cancel


@asynccontextmanager
async def lifespan(_app):
    yield
    with lock:
        finish(cancel)
        pending = list(threads)
    deadline = time.monotonic() + 3
    for thread in pending:
        thread.join(max(0, deadline-time.monotonic()))


app = FastAPI(title="ThermoGuard AI", lifespan=lifespan)
app.include_router(dataset_api.router)
if (ROOT/"fault_lab.py").is_file():
    from fault_lab import router as fault_router
    app.include_router(fault_router)


@app.middleware("http")
async def local_requests(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.method != "GET":
        origin = request.headers.get("origin")
        if (origin and origin != f"{request.url.scheme}://{request.headers['host']}") or (
                request.headers.get("sec-fetch-site") == "cross-site"):
            return JSONResponse({"detail": "Use the local dashboard"}, 403)
        size = request.headers.get("content-length")
        if not size or not size.isdecimal():
            return JSONResponse({"detail": "A fixed content length is required"}, 411)
        limit = {"/api/upload": MAX_VIDEO+65536, "/api/frame": MAX_CSV, "/api/lab/predict": 2_065_536}.get(request.url.path, 65536)
        if int(size) > limit:
            return JSONResponse({"detail": "Request exceeds the size limit"}, 413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path.startswith("/api/") or request.url.path in ("/", "/index.html"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])


def unpack_row(row):
    i, data, ack, sid = row
    return dict(json.loads(data), id=i, ack=bool(ack), session=sid)


def rows(alerts=False, limit=100):
    sql = "SELECT id,data,ack,session FROM readings " + ("WHERE alert=1 " if alerts else "")
    records = db.execute(sql+"ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [unpack_row(row) for row in reversed(records)]


@app.get("/api/health")
def health():
    with lock:
        db.execute("SELECT 1").fetchone()
        return {"service":"ThermoGuard","status":"ready","version":"2.0"}


@app.get("/api/state")
def state():
    with lock:
        stale = live and time.monotonic()-last_frame > 5
        return dict(latest=None if stale else latest, history=rows(), alerts=rows(True),
                    settings=settings, session=session_id, running=running, stale=stale,
                    error="Waiting for Celsius frames" if stale else error)


@app.get("/api/sessions")
def sessions():
    with lock:
        names = "id source started ended frames alerts peak".split()
        return [dict(zip(names, row)) for row in db.execute(
            "SELECT id,source,started,ended,frames,alerts,peak FROM sessions ORDER BY id DESC LIMIT 200")]


@app.post("/api/settings")
def limits(value: Limits):
    global settings
    if value.warning >= value.critical:
        raise HTTPException(422, "Critical must exceed warning")
    with lock:
        with db:
            db.execute("REPLACE INTO config VALUES(1,?)", (value.model_dump_json(),))
        settings = value.model_dump()
        return settings


@app.post("/api/ack/{i}")
def ack(i: int):
    with lock, db:
        if not db.execute("UPDATE readings SET ack=1 WHERE id=? AND alert=1", (i,)).rowcount:
            raise HTTPException(404, "Alert not found")
        if latest and latest["id"] == i:
            latest["ack"] = True
        return {"ok": True}


def validate_size(a):
    if (a is None or min(a.shape[:2]) < 2 or max(a.shape[:2]) > 8192 or
            a.shape[0]*a.shape[1] > 16_000_000):
        raise ValueError("Use a frame of at least 2 x 2 and at most 16 megapixels")


def record(frame, source, token, classify=False, file_id=None):
    global latest, last_frame
    if token.is_set():
        return False
    config = settings
    validate_size(frame)
    if frame.ndim == 2 and config["roi"] != "full":
        i = ("left", "center", "right").index(config["roi"])
        width = frame.shape[1]
        if width < 6:
            raise ValueError("Select the full region for grids narrower than six columns")
        frame = frame[:, i*width//3:(i+1)*width//3]
    pred = ml.predict(frame) if classify else None
    result = analyze(frame[75:] if pred else frame, config)
    if pred:
        label, score = pred
        result.update(diagnosis=f"Lab model · {label} · verify visually", confidence=float(score))
    image = result.pop("image")
    result.update(time=now(), source=source, limits=config, file_id=file_id)
    if result["status"] == "Review":
        result["attention"] = ("Possible bearing corrosion" in result["diagnosis"] if pred else
                               result["contrast"] >= config["rise"])
    else:
        result["attention"] = result["status"] in ("Warning", "Critical")
    with lock:
        if token is not cancel or token.is_set():
            return False
        alert = result["attention"] and (not latest or not latest.get("attention") or
                 latest["status"] != result["status"] or latest["limits"] != config)
        with db:
            i = db.execute("INSERT INTO readings(data,alert,session) VALUES (?,?,?)",
                           (json.dumps(result), int(alert), session_id)).lastrowid
            db.execute("""UPDATE sessions SET frames=frames+1, alerts=alerts+?,
                       peak=CASE WHEN peak IS NULL OR peak < ? THEN ? ELSE peak END WHERE id=?""",
                       (int(alert), result["peak"], result["peak"], session_id))
        latest = dict(result, id=i, ack=False, image=image, session=session_id)
        last_frame = time.monotonic()
        return True


def single(frame, source, classify=False, file_id=None):
    token = begin(source)
    try:
        if not record(frame, source, token, classify, file_id):
            raise HTTPException(409, "A newer source replaced this request")
        return {"ok": True}
    except (ValueError, cv2.error) as exc:
        raise HTTPException(422, str(exc) if isinstance(exc, ValueError) else "Frame decoding failed") from exc
    finally:
        finish(token)


@app.post("/api/data/{id}/analyze")
def dataset_frame(id: str, mode: Literal["thermal", "visual"] = "thermal"):
    bgr, grid, group = dataset_api.load(id)
    visual = mode == "visual"
    return single(bgr if visual else grid, f"{id} · {group} · {mode}", visual, id)


def capture(token, source, path):
    camera = isinstance(path, int)
    if camera and not camera_lock.acquire(timeout=3):
        raise ValueError("Camera is busy. Close other capture programs and try again.")
    cap = None
    try:
        if token.is_set():
            return
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            raise ValueError("Cannot open camera or video")
        fps = cap.get(cv2.CAP_PROP_FPS)
        fps = fps if 1 <= fps <= 240 else 25
        stride = max(1, round(fps/4))
        n = 0
        while not token.is_set():
            started = time.monotonic()
            if n and not camera:
                for _ in range(stride-1):
                    if token.is_set() or not cap.grab():
                        return
            ok, frame = cap.read()
            if not ok:
                if n and not camera:
                    break
                raise ValueError("No frames received. Check source and format.")
            if not record(frame, source, token):
                break
            n += 1
            interval = .5 if camera else stride/fps
            token.wait(max(0, started+interval-time.monotonic()))
    finally:
        if cap is not None:
            cap.release()
        if camera:
            camera_lock.release()


def worker(token, source, path, group, mode):
    global error
    try:
        if group:
            files = dataset_api.ids_for_group(group)
            if not files:
                raise ValueError("Study group unavailable")
            for name in files:
                if token.is_set():
                    break
                _, grid, _ = dataset_api.load(name)
                record(grid, source, token, file_id=name)
                token.wait(.5)
        elif mode:
            start = time.monotonic()
            while not token.is_set():
                record(demo(mode == "hot", time.monotonic()-start), source, token)
                token.wait(.5)
        else:
            capture(token, source, path)
    except Exception as exc:
        log.exception("Source stopped")
        with lock:
            if token is cancel and not token.is_set():
                error = str(exc) if isinstance(exc, ValueError) else "Source stopped. Check input and retry."
    finally:
        finish(token)
        with lock:
            threads.discard(threading.current_thread())
        if isinstance(path, str):
            Path(path).unlink(missing_ok=True)


def launch(source, path=None, group=None, mode=None):
    with lock:
        token = begin(source, True)
        thread = threading.Thread(target=worker, args=(token, source, path, group, mode), daemon=True)
        threads.add(thread)
        try:
            thread.start()
        except RuntimeError:
            finish(token)
            threads.discard(thread)
            raise
    return {"ok": True}


@app.post("/api/demo")
def simulation(mode: Literal["normal", "hot"] = "normal"):
    return launch("Simulation · "+mode, mode=mode)


@app.post("/api/camera")
def camera(index: int = 0):
    if not 0 <= index <= 15:
        raise HTTPException(422, "Invalid camera index")
    return launch("Camera · visual", path=index)


@app.post("/api/replay/{group}")
def play(group: Literal["CNL", "CML", "CFL", "HNL", "HML", "HFL"]):
    return launch("Study replay · "+group, group=group)


@app.post("/api/stop")
def stop():
    global error
    with lock:
        finish(cancel)
        error = ""
    return {"ok": True}


@app.post("/api/live")
def listen():
    begin("Sensor · Celsius", True, True)
    return {"ok": True}


def matrix(data):
    if len(data) > MAX_CSV:
        raise HTTPException(413, "CSV size limit is 16 MB")
    try:
        a = np.loadtxt(io.BytesIO(data), delimiter=",", comments=None)
        if a.ndim != 2 or not np.isfinite(a).all() or a.min() < -273.15 or a.max() > 10000:
            raise ValueError
        validate_size(a)
        return a
    except ValueError:
        raise HTTPException(422, "Expected a rectangular Celsius CSV, at least 2 x 2, without headers")


@app.post("/api/frame")
def frame(data: bytes = Body(media_type="text/csv")):
    with lock:
        if not live:
            raise HTTPException(409, "Start live CSV mode first")
        token = cancel
    with sensor_lock:
        try:
            if not record(matrix(data), "Sensor · Celsius", token):
                raise HTTPException(409, "The stream has stopped")
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    return {"ok": True}


def still(data, source):
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "BMP")) as image:
            if max(image.size) > 8192 or image.width*image.height > 16_000_000:
                raise HTTPException(413, "Image exceeds 16 megapixels or 8192 pixels per side")
        a = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        validate_size(a)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, cv2.error) as exc:
        raise HTTPException(422, "Unable to decode image") from exc
    return single(a, source, True)


@app.post("/api/example/{label}")
def example(label: Literal["healthy", "corroded"]):
    return still((ROOT/"ml"/"examples"/(label+".jpg")).read_bytes(), "Dataset · "+label)


@app.post("/api/grid/{label}")
def study_grid(label: Literal["healthy", "corroded"]):
    a = matrix((ROOT/"samples"/f"flir_{label}.csv").read_bytes())
    return single(a, "FLIR grid · "+label)


@app.post("/api/upload")
def upload(file: UploadFile, radiometric: bool = False):
    ext = Path(file.filename or "").suffix.lower()
    video = ext in (".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v")
    limit = MAX_VIDEO if video else MAX_CSV if ext == ".csv" else MAX_IMAGE
    if not file.size:
        raise HTTPException(422, "Choose a non-empty file")
    if file.size > limit:
        raise HTTPException(413, f"Maximum size for this input is {limit//1_000_000} MB")
    if radiometric:
        if ext not in (".jpg", ".jpeg"):
            raise HTTPException(422, "Choose a radiometric FLIR JPEG")
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/"frame.jpg"
            with source.open("wb") as out:
                shutil.copyfileobj(file.file, out)
            try:
                grid = flyr.unpack(str(source)).celsius
                validate_size(grid)
            except Exception as exc:
                raise HTTPException(422, "Cannot recover a valid FLIR temperature grid. Try visual mode.") from exc
        return single(grid, "FLIR JPEG · Celsius")
    if video:
        out = tempfile.NamedTemporaryFile(suffix=ext, delete=False)
        try:
            with out:
                shutil.copyfileobj(file.file, out)
            return launch("Video · visual", path=out.name)
        except Exception:
            Path(out.name).unlink(missing_ok=True)
            raise
    if ext == ".csv":
        return single(matrix(file.file.read()), "CSV · Celsius")
    if ext not in (".jpg", ".jpeg", ".png", ".bmp"):
        raise HTTPException(415, "Expected JPG, PNG, BMP, CSV or a supported video")
    return still(file.file.read(), "Image · visual")


def csv_chunks(session, last):
    out = io.StringIO()
    fields = "id session time source file_id status zone peak mean min contrast diagnosis confidence attention ack limits"
    writer = csv.DictWriter(out, fieldnames=fields.split(), extrasaction="ignore")
    writer.writeheader()
    after = 0
    while True:
        sql = "SELECT id,data,ack,session FROM readings WHERE id>? AND id<=?"
        args = [after, last]
        if session is not None:
            sql += " AND session=?"
            args.append(session)
        with lock:
            records = db.execute(sql+" ORDER BY id LIMIT 500", args).fetchall()
        for row in records:
            data = unpack_row(row)
            data["limits"] = json.dumps(data["limits"])
            writer.writerow(data)
        yield out.getvalue()
        if len(records) < 500:
            break
        after = records[-1][0]
        out.seek(0)
        out.truncate(0)


@app.get("/api/history.csv")
def export(session: int | None = None):
    with lock:
        if session is not None and not db.execute("SELECT 1 FROM sessions WHERE id=?", (session,)).fetchone():
            raise HTTPException(404, "Session not found")
        last = db.execute("SELECT COALESCE(MAX(id),0) FROM readings").fetchone()[0]
    return StreamingResponse(csv_chunks(session, last), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=history.csv"})


@app.get("/api/report.pdf")
def report():
    with lock:
        if not latest or (live and time.monotonic()-last_frame > 5):
            raise HTTPException(409, "Analyze a current frame first")
        r = latest.copy()
        history = rows()
    return Response(render_inspection(r, history), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=inspection.pdf"})


ui = ROOT/"frontend"/"dist"
if not (ui/"index.html").exists():
    ui = ROOT/"frontend"
app.mount("/", StaticFiles(directory=ui, html=True), name="ui")



