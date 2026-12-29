"""Uncalibrated source geometry, separate from print verification."""

import csv, sys, hashlib
from pathlib import Path
from PIL import Image
from imprintqr.damage import layout, damage
from qrcode.util import pattern_position

root = Path(sys.argv[1])


def matrix(i, arm, n):
    img = Image.open(root / f"{i}-{arm}.png").convert("RGB")
    assert img.size == (16 * (n + 8),) * 2
    small = img.resize((n + 8,) * 2, Image.Resampling.NEAREST)
    assert img.tobytes() == small.resize(img.size, Image.Resampling.NEAREST).tobytes()
    assert all(
        small.getpixel((x, y)) == (255, 255, 255)
        for x in range(n + 8)
        for y in range(n + 8)
        if min(x, y, n + 7 - x, n + 7 - y) < 4
    )
    return [
        [small.getpixel((x + 4, y + 4)) for x in range(n)] for y in range(n)
    ], hashlib.sha256(small.tobytes()).hexdigest()


with open("geometry.csv", "w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "id modules border alignment_flips other_fixed_flips minimum_spare nominal_spare damaged_words imprint_rgb_sha256 matched_rgb_sha256".split()
    )
    for r in csv.DictReader(open("panel.csv")):
        i, v, e = r["id"], int(r["version"]), r["ec"]
        n = 17 + 4 * v
        I, ih = matrix(i, "I", n)
        M, mh = matrix(i, "M", n)
        raw = [[p == (0, 0, 0) for p in row] for row in M]
        data = set(layout(v, e)[0])
        centres = pattern_position(v)
        fixed = {
            (y, x)
            for y in range(n)
            for x in range(n)
            if (y, x) not in data
            and raw[y][x]
            != (sum(a * b for a, b in zip(I[y][x], (299, 587, 114))) < 128000)
        }
        aligned = {
            (y, x)
            for y, x in fixed
            if any(
                abs(y - c) <= 2 and abs(x - d) <= 2
                for c in centres
                for d in centres
                if (c, d) not in [(6, 6), (n - 7, 6), (6, n - 7)]
            )
        }
        margin, words = damage(raw, I, v, e)
        minimum = min(damage(raw, I, v, e, t)[0] for t in (96000, 128000, 160000))
        assert minimum >= 1 and margin == int(r["spare"])
        w.writerow(
            [
                i,
                n,
                4,
                len(aligned),
                len(fixed - aligned),
                minimum,
                margin,
                words,
                ih,
                mh,
            ]
        )
