"""Single-frame inspection summary with a comparable, within-run trace."""
from base64 import b64decode
from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen.canvas import Canvas


def render_inspection(r, history):
    out = BytesIO()
    c = Canvas(out, pagesize=(595, 842))
    c.setTitle(f"ThermoGuard | Inspection {r['id']}")
    ink, teal, muted = "#132F39", "#007365", "#4D646A"

    def label(x, y, string, size=11, color=ink, bold=False):
        c.setFillColor(HexColor(color))
        face = "Helvetica-Bold" if bold else "Helvetica"
        c.setFont(face, size)
        c.drawString(x, y, string)

    def paragraph(y, text):
        for line in simpleSplit(text, "Helvetica", 11, 510):
            label(42, y, line)
            y -= 15

    label(42, 802, "THERMOGUARD     /     INSPECTION RECORD", 10, teal, True)
    label(432, 802, f"RUN {r['session']}   /   #{r['id']}", 10, muted)
    label(42, 765, r["source"], 21, ink, True)
    label(42, 744, r["time"] + "     |     " + ("Reviewed" if r["ack"] else
          "Review requested" if r["attention"] else "No review requested"), 10, muted)
    image = ImageReader(BytesIO(b64decode(r["image"].split(",")[1])))
    c.setFillColor(HexColor(ink))
    c.roundRect(42, 461, 510, 266, 6, fill=1, stroke=0)
    c.drawImage(image, 42, 464, 510, 260, preserveAspectRatio=True)
    calibrated = r["peak"] is not None
    limits = r["limits"]
    scope = limits["roi"] if calibrated else "visual"
    label(42, 433, f"{r['status']}   /   {r['zone']}", 16, ink, True)
    label(42, 412, r["diagnosis"])
    if calibrated:
        stats = "Peak {peak} °C     Mean {mean} °C     Minimum {min} °C".format(**r)
        config = "Warning {warning} °C   Critical {critical} °C   Contrast {rise} °C".format(**limits)
    else:
        stats = "Brightness only. No temperature measurement."
        config = f"Visual contrast threshold {limits['rise']} percentage points"
        if r["confidence"] is not None:
            config = f"Experimental model score {r['confidence']:.1%}    |    Uncalibrated"
    label(42, 390, stats + f"     Contrast {r['contrast']} " + ("°C" if calibrated else "pp"))
    label(42, 369, f"Region   {scope}    /    {config}", 10, muted)
    key = "peak" if calibrated else "contrast"
    unit = "°C" if calibrated else "pp"
    values = []
    for row in reversed(history):
        if row["session"] != r["session"] or row["limits"] != limits:
            break
        values.append(row[key])
    values.reverse()
    title = "Peak temperature" if calibrated else "Brightness contrast"
    if len(values) > 1:
        label(42, 334, f"{title} in sample order", 13, teal, True)
        label(416, 334, f"Last {len(values)} readings", 10, muted)
        low, high = min(values), max(values)
        if high == low:
            high, low = high + 1, low - 1
        for i in range(3):
            y = 235 + 38*i
            label(42, y-3, f"{low+(high-low)*i/2:.2f} {unit}", 9, muted)
            c.setStrokeColor(HexColor("#D9E6E5"))
            c.line(106, y, 552, y)
        curve = c.beginPath()
        for i, value in enumerate(values):
            draw = curve.lineTo if i else curve.moveTo
            draw(106 + 446*i/(len(values)-1), 235+76*(value-low)/(high-low))
        c.setLineWidth(1.7)
        c.setStrokeColor(HexColor(teal))
        c.drawPath(curve)
        label(42, 213, "Sample spacing represents acquisition order. Replay timing is artificial.", 10, muted)
    else:
        label(42, 328, "Single-frame assessment", 13, teal, True)
        paragraph(303, "One frame cannot establish a heating rate. Collect a series at the same operating load, camera angle and region before interpreting changes over time.")
    label(42, 181, "Recommended checks", 13, teal, True)
    if r["source"].startswith("Simulation"):
        action = "This generated frame tests the alert logic only. Repeat the procedure with verified sensor data before drawing any conclusions about a motor."
    elif r["confidence"] is not None:
        action = "Confirm the load and framing independently. In the held-out no-load test, the model missed all 76 corrosion examples. A healthy prediction cannot rule out damage."
    elif not calibrated:
        action = "Confirm the palette and exclude text overlays. Use a calibrated temperature grid to evaluate actual heat. A bright pixel can be a label or a reflection."
    elif r["attention"]:
        action = "Ask the laboratory supervisor to review the marked point and verify whether it belongs to the motor. Check the camera settings, reflections and operating load against the validated baseline."
    else:
        action = "Compare the scene with a healthy baseline at the same load and ambient conditions. The configured thresholds alone cannot certify the motor as healthy."
    paragraph(158, action)
    paragraph(99, "Regions refer to image coordinates. For a selected third of a frame, location describes that crop only. This screening tool does not confirm a component fault or control equipment.")
    label(42, 39, "INDUCTION MOTOR THERMAL FAULT DETECTION     /     LABORATORY PROTOTYPE", 9, muted)
    c.save()
    return out.getvalue()
