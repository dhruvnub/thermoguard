"""Generate a compact, standalone cross-validation plot as accessible SVG."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def write_chart(data):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 310" width="740" height="310" role="img">',
             '<title>Cross-validation recall by excluded load. No-load corrosion recall was zero.</title>',
             '<rect width="740" height="310" fill="#f5f8f7" rx="16"/>',
             '<g font-family="Segoe UI,Arial,sans-serif" fill="#102e40" font-size="15">',
             '<text x="24" y="35" font-size="21" font-weight="bold">How many frames were classified correctly?</text>',
             '<text x="24" y="60">Each row tests a load condition excluded from training.</text>']
    for x, col, lab in [(186, "#13776f", "Healthy"), (465, "#b54a25", "Corroded")]:
        parts.append(f'<text x="{x}" y="101" font-weight="bold" fill="{col}">{lab}</text>')
    for row, (group, lab) in enumerate([("NL","No load"), ("ML","Medium load"), ("FL","Full load"), ("pooled","All folds")]):
        y = 133 + row * 45
        parts.append(f'<text x="24" y="{y}" font-weight="bold">{lab}</text>')
        for cls, (x, col) in enumerate([(186, "#13776f"), (465,"#b54a25")]):
            counts = data[group]["confusion"][cls]
            good, total = counts[cls], sum(counts)
            width = 145*good/total
            parts += [f'<rect x="{x}" y="{y-12}" width="145" height="13" rx="3" fill="#dce6e5"/>',
                      f'<rect x="{x}" y="{y-12}" width="{width:.2f}" height="13" rx="3" fill="{col}"/>',
                      f'<text x="{x+155}" y="{y}">{good}/{total}</text>']
    (HERE / "recall.svg").write_text("\n".join(parts + ["</g></svg>"]), encoding="utf-8")


if __name__ == "__main__":
    write_chart(json.loads((HERE / "metrics.json").read_text(encoding="utf-8")))
