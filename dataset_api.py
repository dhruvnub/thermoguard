"""Read-only local index of the public FLIR study. See datasets/README.md."""
from __future__ import annotations

import csv
import re
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse

ROOT = Path(__file__).resolve().parent / "datasets"
GROUPS = ("HNL", "HML", "HFL", "CNL", "CML", "CFL")
router = APIRouter(prefix="/api/data", tags=["Study library"])
CACHE = {"Cache-Control": "private, max-age=3600"}


@lru_cache(maxsize=1)
def _catalogue() -> dict:
    try:
        with (ROOT / "index.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = {}
            for row in csv.DictReader(stream):
                key = row["id"]
                if not re.fullmatch("FLIR[0-9]{4}", key) or key in rows or row["group"] not in GROUPS:
                    raise ValueError("Unexpected identifier in study index")
                for name in ("peak","min","mean","contrast","spot"):
                    row[name] = float(row[name]) if row[name] else None
                rows[key] = row
            if len(rows) != 488:
                raise ValueError("Incomplete study index")
            return rows
    except (OSError, KeyError, TypeError, ValueError, csv.Error) as exc:
        raise HTTPException(503, "Study index unavailable. See datasets/README.md.") from exc


def _row(id: str) -> dict:
    row = _catalogue().get(id)
    if row is None:
        raise HTTPException(404, "Unknown study frame")
    return row


def _file(path: str) -> Path:
    p = (ROOT / path).resolve()
    if not p.is_relative_to(ROOT) or not p.is_file():
        raise HTTPException(503, "Study asset unavailable. Verify the local files.")
    return p


def ids_for_group(group: str) -> list[str]:
    if group not in GROUPS:
        raise HTTPException(404, "Unknown study group")
    return sorted(k for k, row in _catalogue().items() if row["group"] == group)


def _grid(row: dict) -> np.ndarray:
    try:
        grid = np.loadtxt(_file(row["csv"]), delimiter=",")
        if grid.shape != (120, 160) or not np.isfinite(grid).all():
            raise ValueError
        return grid
    except (OSError, ValueError) as exc:
        raise HTTPException(503, "Temperature matrix unavailable") from exc


def load(id: str) -> tuple[np.ndarray, np.ndarray, str]:
    row = _row(id)
    try:
        data = _file(row["image"]).read_bytes()
        bgr = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if bgr is None or bgr.shape != (480, 640, 3):
            raise ValueError
        return bgr, _grid(row), row["group"]
    except (OSError, cv2.error, ValueError) as exc:
        raise HTTPException(503, "Study frame unavailable") from exc


@router.get("")
def catalogue():
    return [{k: row[k] for k in ("id","group","peak","mean","min","contrast","zone","spot")}
            for row in _catalogue().values()]


@router.get("/{id}.jpg")
def image(id: str):
    return FileResponse(_file(_row(id)["image"]), media_type="image/jpeg", headers=CACHE)


@router.get("/{id}.png")
def thermal_preview(id: str):
    grid = _grid(_row(id))
    low, high = min(23., float(grid.min())), max(93., float(grid.max()))
    scaled = np.clip((grid-low)*255/(high-low), 0, 255).astype(np.uint8)
    scaled = cv2.resize(scaled, (640,480), interpolation=cv2.INTER_LINEAR)
    ok, preview = cv2.imencode(".png", cv2.applyColorMap(scaled, cv2.COLORMAP_INFERNO))
    if not ok:
        raise HTTPException(503, "Preview unavailable")
    return Response(content=preview.tobytes(), media_type="image/png", headers=CACHE)


@router.get("/{id}.csv")
def temperatures(id: str):
    path = _file(_row(id)["csv"])
    return FileResponse(path, media_type="text/csv", filename=path.name, headers=CACHE)


@router.get("/{group}.mp4")
def sequence(group: str):
    if group not in GROUPS:
        raise HTTPException(404, "Unknown study group")
    return FileResponse(_file(f"Videos/{group}.mp4"), media_type="video/mp4", headers=CACHE)
