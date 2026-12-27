"""Post hoc ZBar diagnostics only. Use the original grids, no selector tuning."""

from audit import root, folder, cases, Image, csv, core
from pyzbar.pyzbar import decode, ZBarSymbol
from qrcode.util import pattern_position
import scoring


def status(im, d):
    q = decode(im, symbols=[ZBarSymbol.QRCODE])
    return "1" if [r.data for r in q] == [d.encode()] else "X" if q else "0"


with (root / "outcomes.csv").open() as f:
    rows = [
        r for r in csv.DictReader(f) if r["mode"] == "resilient" and r["engine"] == "py"
    ]
with (root / "controls.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "alignmentFlips", "plain16", "original1to16", "plain1to16"])
    for r in rows:
        i = int(r["id"])
        v = int(r["version"])
        d = cases[i]["data"]
        raw = core._encode(d, v, r["ec"], int(r["mask"]), "byte")
        mat = core._candidate_matrix(raw, None)
        n = len(mat)
        grid = Image.frombytes(
            "RGBA", (n, n), (folder / f"py-resilient-{i}.rgba").read_bytes()
        ).convert("RGB")
        centers = pattern_position(v)
        flips = sum(
            scoring._is_dark(grid.getpixel((x, y))) != bool(raw[y][x])
            for a in centers
            for b in centers
            if (a, b) not in [(6, 6), (6, n - 7), (n - 7, 6)]
            for x in range(a - 2, a + 3)
            for y in range(b - 2, b + 3)
        )
        plain = status(core._render(mat), d)
        extra = ["", ""]
        if i in (32, 35):
            for s in range(1, 17):
                with Image.open(folder / f"py-resilient-{i}-{s}.png") as im:
                    extra[0] += status(im, d)
                extra[1] += status(core._render(mat, s), d)
        w.writerow([i, flips, plain, *extra])
