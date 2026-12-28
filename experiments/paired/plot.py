"""Produce the paired differences chart from the published contrasts."""

import csv
from pathlib import Path

root = Path(__file__).resolve().parent
with (root / "contrasts.csv").open() as f:
    rows = {(r["endpoint"], r["control"]): r for r in csv.DictReader(f)}
items = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="466" viewBox="0 0 900 466" role="img" aria-label="ImprintQR exact-read differences against plain controls with 95 percent confidence intervals"><rect width="900" height="466" fill="white"/><g font-family="Arial,sans-serif" fill="#202c37" font-size="16">'
]


def text(x, y, s, bold=400, anchor="start"):
    items.append(
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{bold}">{s}</text>'
    )


def pos(n):
    return 690 + 38 * n


text(18, 30, "ImprintQR minus plain QR  ·  percentage points", 700)
text(
    18,
    53,
    "Each interval uses 1,000 paired destinations. Negative values favor the plain code.",
)
for n in range(-12, 5, 2):
    x = pos(n)
    items.append(
        f'<path d="M{x} 91V422" stroke="{"#415565" if not n else "#dae1e5"}" stroke-width="{2 if not n else 1}"/>'
    )
    text(x, 81, str(n), 400, "middle")
for j, (endpoint, title) in enumerate(
    [("clean", "Clean images"), ("stress", "144 px simulations")]
):
    y = 115 + j * 173
    text(18, y, title, 700)
    for k, (control, label) in enumerate(
        [("N", "Standard qrcode"), ("M", "Matched grid"), ("P", "Plain ImprintQR*")]
    ):
        yy = y + 36 + 39 * k
        r = rows[endpoint, control]
        val, low, high = [float(r[t]) for t in ("gap_pp", "low_pp", "high_pp")]
        color = "#00765e" if val > 0 else "#ab4429"
        items.append(
            f'<path d="M{pos(low)} {yy}H{pos(high)}" stroke="{color}" stroke-width="4"/><circle cx="{pos(val)}" cy="{yy}" r="6" fill="{color}"/>'
        )
        text(18, yy + 6, label)
        text(881, yy + 6, f"{val:+.2f}", 700, "end")
text(
    18,
    450,
    "95% confidence intervals.   * Additional comparison chosen after the initial results.",
)
(root / "differences.svg").write_text("".join(items) + "</g></svg>\n")
