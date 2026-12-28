"""Local sensitivity study around Phase 4I.4c false Micro QR detection."""

from probes import root, rows, grid, core, case
from PIL import Image, ImageFilter
import zxingcpp as z
from concurrent.futures import ProcessPoolExecutor
import csv, json

r = rows["3302v7"]
data = case(3302)[1]


def read(im, fmt):
    q = z.read_barcode(im, formats=fmt, text_mode=z.TextMode.Plain)
    if q is None:
        return ["0", "", "", ""]
    return [
        "1" if q.text == data else "X",
        str(q.format),
        json.dumps(q.text) if q.text != data else "",
        str(q.position) if q.text != data else "",
    ]


def scan(m):
    out = []
    full, plain = grid(3302, 7, "L", m)
    for arm, g in [("imprint", full), ("plain", plain)]:
        src = core._render(g, 8)
        for width in range(129, 138):
            scaled = src.resize((width, width), Image.Resampling.LANCZOS)
            for dx, dy in ((0, 0), (-0.125, 0), (0.125, 0), (0, -0.125), (0, 0.125)):
                shifted = scaled.transform(
                    (width, width),
                    Image.Transform.PERSPECTIVE,
                    (1, 0, float(r["dx"]) + dx, 0, 1, float(r["dy"]) + dy, 0, 0),
                    Image.Resampling.BICUBIC,
                    fillcolor="white",
                )
                for radius in (1.10, 1.15, 1.20, 1.25, 1.30):
                    im = shifted.filter(ImageFilter.GaussianBlur(radius))
                    broad = read(im, z.BarcodeFormat.QRCode)
                    restricted = read(im, z.BarcodeFormat.QRCodeModel2)
                    out.append([m, arm, width, dx, dy, radius, *broad, *restricted])
    return out


if __name__ == "__main__":
    with (root / "micro.csv").open("w") as f, ProcessPoolExecutor(4) as pool:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "mask arm width dx dy radius broad format value position model2 narrow_format narrow_value narrow_position".split()
        )
        for batch in pool.map(scan, range(8)):
            w.writerows(batch)
