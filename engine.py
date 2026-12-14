"""Frame-level screening. Inputs are Celsius matrices or display-only BGR frames."""
import base64
from functools import lru_cache

import cv2
import numpy as np


@lru_cache(maxsize=1)
def _scene():
    """Draw a synthetic finned motor in side elevation, shaft on the left."""
    y, x = np.indices((432, 768), dtype=np.float32)
    a = 24 + y * .005 + np.cos(x / 60) * .24

    def rect(x1, y1, x2, y2, v):
        cv2.rectangle(a, (x1, y1), (x2, y2), v, -1)

    def oval(cx, cy, rx, ry, v):
        cv2.ellipse(a, (cx, cy), (rx, ry), 0, 0, 360, v, -1)

    def bolt(cx, cy):
        oval(cx, cy, 7, 7, 37)
        oval(cx, cy, 5, 5, 48)
        rect(cx - 3, cy, cx + 3, cy + 1, 40)

    # Base, tie-down feet and ribs.
    rect(110, 369, 688, 382, 32)
    rect(115, 383, 684, 387, 28)
    for i in (211, 492):
        rect(i, 307, i + 78, 361, 42)
        rect(i - 24, 354, i + 99, 368, 38)
        for j in (i - 9, i + 86):
            rect(j - 6, 348, j + 6, 355, 32)
        for j in range(i + 5, i + 77, 17):
            rect(j, 325, j + 4, 353, 46)
    # Cable, terminal box and gland.
    cv2.line(a, (474, 66), (753, 19), 33, 11)
    rect(345, 44, 478, 119, 43)
    rect(341, 38, 482, 48, 39)
    rect(363, 56, 460, 97, 46)
    rect(478, 52, 505, 80, 37)
    rect(488, 50, 496, 82, 41)
    for j in (354, 471):
        bolt(j, 64)
    # Rear fan cover.
    oval(624, 219, 69, 103, 37)
    rect(571, 116, 625, 322, 38)
    for j in range(147, 301, 13):
        rect(613, j, 668 - int(((j - 219) / 15) ** 2), j + 4, 31)
    rect(584, 110, 604, 328, 43)
    # End shield and bearing housing.
    oval(228, 219, 85, 113, 44)
    oval(209, 219, 62, 98, 48)
    for j in (153, 284):
        bolt(183, j)
    rect(124, 169, 195, 269, 49)
    oval(125, 219, 17, 50, 45)
    rect(104, 184, 127, 254, 47)
    rect(37, 200, 114, 238, 39)
    rect(38, 203, 115, 209, 35)
    rect(43, 214, 91, 219, 43)
    # Stator housing and radial cooling fins.
    rect(224, 106, 581, 332, 49)
    for j in range(108, 332, 13):
        rect(243, j, 568, j + 7, 53)
        rect(251, j, 562, j + 1, 55)
    for i in (213, 573):
        rect(i, 103, i + 14, 335, 46)
        rect(i + 2, 104, i + 5, 334, 50)
        for j in (125, 313):
            bolt(i + 7, j)
    rect(356, 185, 473, 248, 43)
    rect(359, 188, 470, 245, 46)
    for j in range(199, 238, 8):
        rect(371, j, 457, j + 2, 42)
    body = (a > 35).astype(np.float32)
    a += body * (5.2 * np.exp(-((x-387)/175)**2 - ((y-215)/110)**2)
                 + 2.2 * np.cos((y-209)/47))
    # The synthetic fault heats the drive-end housing and nearby shield.
    spot = np.exp(-((x-146)/47)**2 - ((y-219)/39)**2)
    a = cv2.GaussianBlur(a, (11, 11), 2.2)
    a += np.random.default_rng(82).normal(0, .25, a.shape).astype(np.float32)
    return a, body, spot


def demo(hot: bool, t: float) -> np.ndarray:
    base, body, spot = _scene()
    wave = float(np.sin(t * .81))
    return base + body * (wave * .78 + .4 * np.cos(t * .43)) + spot * (
        46 + 2 * wave if hot else 4 + wave
    )


def _zone(x, y):
    if y < .25:
        return "Upper region"
    if y > .75:
        return "Lower region"
    if x < .33:
        return "Left end"
    if x > .67:
        return "Right end"
    return "Central housing region"


def _render(frame, visual, x, y, label):
    if visual:
        out = frame.copy()
    else:
        # Stable reference range across demos, expanding for out-of-range data.
        lo, hi = min(23, float(frame.min())), max(93, float(frame.max()))
        gray = np.clip((frame - lo) * (255 / (hi - lo)), 0, 255).astype('uint8')
        out = cv2.applyColorMap(gray, cv2.COLORMAP_INFERNO)
    h, w = out.shape[:2]
    scale = min(1024 / w, 768 / h)
    if scale < 1 or w < 640:
        scale = min(scale, 768 / w)
        out = cv2.resize(out, (max(1, round(w * scale)), max(1, round(h * scale))),
                         interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    else:
        scale = 1
    h, w = out.shape[:2]
    pt = (min(w-1, int((x+.5)*scale)), min(h-1, int((y+.5)*scale)))
    for color, thickness in [((15, 14, 20), 4), ((255, 255, 255), 1)]:
        cv2.circle(out, pt, 14, color, thickness, cv2.LINE_AA)
        cv2.drawMarker(out, pt, color, cv2.MARKER_CROSS, 11, thickness, cv2.LINE_AA)
    if w >= 130 and h >= 80:
        left = max(0, min(w-120, pt[0]+17 if pt[0]<w-140 else pt[0]-137))
        top = max(0, min(h-30, pt[1]-31))
        cv2.rectangle(out, (left, top), (left+119, top+29), (28, 27, 26), -1)
        cv2.putText(out, label, (left+8, top+20), cv2.FONT_HERSHEY_SIMPLEX,
                    .52, (255, 255, 255), 1, cv2.LINE_AA)
    ok, encoded = cv2.imencode('.jpg', out, [cv2.IMWRITE_JPEG_QUALITY, 89])
    if not ok:
        raise ValueError('Unable to encode preview')
    return 'data:image/jpeg;base64,' + base64.b64encode(encoded).decode('ascii')


def analyze(frame, settings):
    """Return JSON-serializable measurements. No learned fault inference here."""
    frame = np.asarray(frame)
    visual = frame.ndim == 3
    if frame.ndim not in (2, 3) or min(frame.shape[:2]) < 2:
        raise ValueError('Expected a 2D Celsius matrix or a BGR image of at least 2 x 2')
    if visual:
        if frame.shape[2] != 3 or frame.dtype != np.uint8:
            raise ValueError('Visual frames require 8-bit BGR')
        values = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32) * (100/255)
    else:
        values = frame = frame.astype(np.float64, copy=False)
        if not np.isfinite(values).all() or frame.min() < -273.15 or frame.max() > 10000:
            raise ValueError('Invalid Celsius values')
    low, peak, _, (x, y) = cv2.minMaxLoc(values)
    contrast = peak - float(np.percentile(values, 75))
    zone = _zone((x + .5)/values.shape[1], (y + .5)/values.shape[0]) if peak > low else 'Uniform field'
    if visual:
        status = 'Review'
        diagnosis = ('Bright region detected' if contrast >= settings['rise'] else 'Visual inspection')
        diagnosis += ' · temperature unavailable'
    elif peak >= settings['critical']:
        status, diagnosis = 'Critical', 'Critical peak threshold reached'
    elif peak >= settings['warning']:
        status, diagnosis = 'Warning', 'Elevated peak temperature'
    elif contrast >= settings['rise']:
        status, diagnosis = 'Warning', 'High thermal contrast'
    else:
        status, diagnosis = 'Normal', 'Within configured thresholds'
    return dict(status=status, zone=zone, peak=None if visual else round(peak, 2),
                mean=None if visual else round(float(values.mean()), 2),
                min=None if visual else round(low, 2), contrast=round(contrast, 2),
                diagnosis=diagnosis, confidence=None,
                image=_render(frame, visual, x, y, 'BRIGHTEST' if visual else f'{peak:.1f} C'))
