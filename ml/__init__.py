"""Bearing study classifier. Runtime uses plain numeric weights and OpenCV."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
LABELS = ("Healthy bearing pattern", "Possible bearing corrosion")


def features(frame):
    """Summarize relative intensities in the right end of the motor housing."""
    # Ignore readouts, logo, base, coupling and the central reticle.
    roi = cv2.cvtColor(frame[120:312, 336:504], cv2.COLOR_BGR2GRAY)
    cells = cv2.resize(roi, (7, 8), interpolation=cv2.INTER_AREA)
    keep = np.ones_like(cells, dtype=bool)
    keep[2:6, 3:] = False
    return cells[keep].astype(np.float64) / 255.0


def logo(frame):
    return (cv2.cvtColor(frame[15:65, 515:628], cv2.COLOR_BGR2GRAY) > 222).astype(np.float32)


@lru_cache(maxsize=1)
def _load():
    with np.load(HERE / "bearing.npz", allow_pickle=False) as data:
        return dict(data)


def predict(bgr):
    """Return (study label, uncalibrated model score), or None for format mismatch."""
    if not isinstance(bgr, np.ndarray) or bgr.shape != (480, 640, 3) or bgr.dtype != np.uint8:
        return None
    if not (HERE / "bearing.npz").is_file():
        return None
    model = _load()
    similarity = cv2.matchTemplate(logo(bgr), model["logo"], cv2.TM_CCORR_NORMED)[0, 0]
    if not similarity >= 0.70:
        return None
    z = float(features(bgr) @ model["weight"] + model["bias"])
    score = 1.0 / (1.0 + np.exp(-abs(z)))
    return LABELS[int(z > 0)], float(score)
