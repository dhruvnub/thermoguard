"""Prepare the public study from the verified original archive. See README.md."""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import cv2
import flyr
import numpy as np

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))
from engine import _zone

ARCHIVE = OUT.parent / "ml" / "motor.zip"
SHA = "c327b9fed107963e91318591d7ba84ead6d1e4966729b42c5870521c4055cda8"
COUNT = {"HNL": 90, "HML": 82, "HFL": 112, "CNL": 76, "CML": 79, "CFL": 49}
LABELS = {"H": "Healthy", "C": "Corroded"}
LOADS = {"NL": "No load", "ML": "Medium load", "FL": "Full load"}
SPOTS = {"FLIR0730": (114, 54), "FLIR0510": (113, 50)}


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        hash_ = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hash_.update(block)
    return hash_.hexdigest()


def export_video(paths: list[Path], target: Path) -> None:
    temp = target.with_suffix(".building.mp4")
    command = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", "2",
               "-vcodec", "mjpeg", "-i", "-", "-an", "-c:v", "libx264", "-crf", "16",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temp)]
    subprocess.run(command, input=b"".join(p.read_bytes() for p in paths), check=True)
    cap = cv2.VideoCapture(str(temp))
    try:
        if cap.get(cv2.CAP_PROP_FPS) != 2 or int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) != len(paths):
            raise ValueError(f"Wrong frame count or playback speed for {target}")
        for _ in paths:
            ok, frame = cap.read()
            if not ok or frame.shape != (480, 640, 3):
                raise ValueError(f"Decode failure in {target}")
    finally:
        cap.release()
    temp.replace(target)


def build() -> None:
    if digest(ARCHIVE) != SHA:
        raise ValueError("Original study archive checksum mismatch")
    if not shutil.which("ffmpeg"):
        raise RuntimeError("Install FFmpeg with libx264 for rebuilding the study")
    rows = []
    files = []
    seen = set()
    videos = OUT / "Videos"
    videos.mkdir(exist_ok=True)
    with ZipFile(ARCHIVE) as archive:
        members = sorted(n for n in archive.namelist() if n.endswith(".jpg"))
        if len(members) != sum(COUNT.values()):
            raise ValueError("Unexpected number of source images")
        for group, count in COUNT.items():
            condition = LABELS[group[0]]
            load = LOADS[group[1:]]
            folder = OUT / f"{group} - {condition} - {load}"
            photos = folder / "Thermal images"
            csvs = folder / "Celsius grids"
            for path in [photos, csvs]:
                path.mkdir(exist_ok=True, parents=True)
            sequence = []
            for name in members:
                match = re.fullmatch(r"Induction Motor-Thermal Images/" + group + r"/(FLIR[0-9]{4})\.jpg", name)
                if not match:
                    continue
                stem = match[1]
                if stem in seen:
                    raise ValueError("Duplicate study identifier " + stem)
                seen.add(stem)
                jpg = photos / (stem + ".jpg")
                gridfile = csvs / (stem + ".csv")
                jpg.write_bytes(archive.read(name))
                image = cv2.imdecode(np.frombuffer(jpg.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
                grid = flyr.unpack(str(jpg)).celsius
                raw = grid
                if image.shape != (480, 640, 3) or grid.shape != (120, 160) or not np.isfinite(grid).all():
                    raise ValueError(f"Invalid study frame {stem}")
                np.savetxt(gridfile, grid, delimiter=",", fmt="%.4f")
                # Derive the same statistics that the app obtains on CSV import.
                grid = np.loadtxt(gridfile, delimiter=",")
                y, x = np.unravel_index(np.argmax(grid), grid.shape)
                peak = float(grid[y, x])
                px, py = SPOTS.get(stem, (None, None))
                rows.append(dict(id=stem, group=group, condition=condition, load=load,
                                 peak=round(peak, 2), mean=round(float(grid.mean()), 2),
                                 min=round(float(grid.min()), 2),
                                 contrast=round(peak-float(np.percentile(grid,75)), 2),
                                 zone=_zone((x+.5)/160, (y+.5)/120),
                                 peak_x=x, peak_y=y, spot_x=px, spot_y=py,
                                 spot=round(float(raw[py, px]), 3) if px is not None else None,
                                 source=name, image=jpg.relative_to(OUT).as_posix(),
                                 csv=gridfile.relative_to(OUT).as_posix()))
                sequence.append(jpg)
                files.extend((jpg,gridfile))
            if len(sequence) != count:
                raise ValueError(f"Expected {count} frames in {group}. Found {len(sequence)}")
            video = videos / f"{group}.mp4"
            export_video(sequence, video)
            files.append(video)
            print(group, count, "frames exported and checked", flush=True)
    index = OUT / "index.csv"
    with index.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    files.append(index)
    with (OUT / "SHA256SUMS.txt").open("w", encoding="utf-8") as stream:
        for p in sorted(files):
            stream.write(f"{digest(p)}  {p.relative_to(OUT).as_posix()}\n")


def check() -> None:
    if digest(ARCHIVE) != SHA:
        raise ValueError("Study archive changed")
    paths = set()
    for line in (OUT / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        expected, rel = line.split("  ", 1)
        path = (OUT / rel).resolve()
        if not path.is_relative_to(OUT) or path in paths or digest(path) != expected:
            raise ValueError("Manifest check failed for " + rel)
        paths.add(path)
    if len(paths) != 983:
        raise ValueError("Expected 488 JPEGs, 488 CSVs, six MP4s and one index")
    print(f"Verified archive plus {len(paths)} files by SHA-256.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify only. No files will be written.")
    args = parser.parse_args()
    if not args.check:
        build()
    check()

