"""Render the README example from the Rust program using only the standard library."""
import argparse
import csv
import io
import math
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FIGURE = ROOT / "docs/stream.svg"


def render():
    command = ["cargo", "run", "--quiet", "--locked", "--offline", "--example", "stream"]
    output = subprocess.check_output(command, cwd=ROOT, text=True)
    rows = list(csv.DictReader(io.StringIO(output)))
    values = [0.0] + [float(row["log_wealth"]) for row in rows]
    hit, = [int(row["step"]) for row in rows if row["first_crossing"] == "true"]
    threshold = math.log(1 / 0.03)
    if len(rows) != 56 or hit != 42 or hit != next(i for i, v in enumerate(values) if v >= threshold):
        raise ValueError("The README example changed")
    if min(values) < -2 or max(values) > 25:
        raise ValueError("Update the vertical plot bounds")

    def x(step):
        return 62 + 14 * step

    def y(value):
        return round(234 - value * 7.2, 2)

    def line(x1, y1, x2, y2, color="#dce4e9", dash="none"):
        return (f'<path d="M{x1} {y1} L{x2} {y2}" fill="none" stroke="{color}" '
                f'stroke-dasharray="{dash}"/>')

    def label(px, py, text, size=15, ink="#455a6a", align="start", weight=400):
        return (f'<text x="{px}" y="{py}" text-anchor="{align}" font-size="{size}" '
                f'font-weight="{weight}" fill="{ink}">{text}</text>')

    points = " ".join(f"{x(i)},{y(v)}" for i, v in enumerate(values))
    hx, hy = x(hit), y(values[hit])
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 888 306" width="888" height="306" role="img">',
        '<title>First alarm at clip 42 in the synthetic stream</title>',
        '<desc>Log wealth crosses the threshold of 3.507 at the sixth consecutive D outcome.</desc>',
        '<rect width="888" height="306" rx="14" fill="#f7f9fb"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
        label(27, 31, "M4 log wealth", 18, "#142d40", weight=700),
        label(851, 31, "Synthetic stream", 15, align="end"),
    ]
    for value in (0, 10, 20, 25):
        parts.extend([line(x(0), y(value), x(56), y(value)),
                      label(49, y(value) + 5, value, align="end")])
    for step in (0, 8, 16, 24, 32, 40, 48, 56):
        parts.extend([line(x(step), 249, x(step), 254, "#a5b4c1"),
                      label(x(step), 271, step, align="middle")])
    parts.extend([
        label(454, 295, "Clip number", align="middle"),
        line(x(0), y(threshold), x(56), y(threshold), "#a0410d", "6 4"),
        label(68, y(threshold)-10, f"Alarm threshold  {threshold:.3f}", 15, "#9b3d0a"),
        f'<polyline fill="none" stroke="#086d70" stroke-width="3.2" stroke-linejoin="round" points="{points}"/>',
        line(hx, hy-8, hx, 139, "#9b3d0a"),
        line(hx, 139, hx-22, 139, "#9b3d0a"),
        f'<circle cx="{hx}" cy="{hy}" r="6.5" stroke="white" stroke-width="2" fill="#b34c0b"/>',
        label(hx-31, 145, f"First alarm at clip {hit}", 18, "#812e09", "end", 700),
        '</g></svg>',
    ])
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the tracked chart")
    expected = render()
    if parser.parse_args().check:
        if expected != FIGURE.read_text(encoding="utf-8"):
            raise SystemExit("Run python scripts/stream_figure.py to update the example chart")
        print("The README chart matches all 56 Rust updates.")
    else:
        FIGURE.write_text(expected, encoding="utf-8", newline="\n")
