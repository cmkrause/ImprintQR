"""Replay both reader APIs against the same images, in an isolated installation."""

from trial import root, rows, core, case
from probes import grid, render
from PIL import Image
from importlib.metadata import version
from pathlib import Path
import sys, csv, zxingcpp as z


def inputs(folder):
    with (folder / "cases.tsv").open() as f:
        for name, data in csv.reader(f, delimiter="\t"):
            with Image.open(folder / name) as im:
                yield name, data, im
    r = rows["3302v7"]
    data = case(3302)[1]
    for mask, width, dy, radius in [(1, 133, 0, 1.2), (4, 129, -0.125, 1.15)]:
        for j, g in enumerate(grid(3302, 7, "L", mask)):
            from PIL import ImageFilter

            im = (
                core._render(g, 8)
                .resize((width, width), Image.Resampling.LANCZOS)
                .transform(
                    (width, width),
                    Image.Transform.PERSPECTIVE,
                    (1, 0, float(r["dx"]), 0, 1, float(r["dy"]) + dy, 0, 0),
                    Image.Resampling.BICUBIC,
                    fillcolor="white",
                )
                .filter(ImageFilter.GaussianBlur(radius))
            )
            yield f"probe-{mask}-{j}", data, im
    normal = core._render(grid(3302, 7, "L", 1)[1], 4)
    import segno, io

    b = io.BytesIO()
    segno.make_micro("12345").save(b, kind="png", scale=10)
    small = Image.open(b).convert("RGB")
    combined = Image.new("RGB", (500, 500), "white")
    combined.paste(normal, (10, 10))
    combined.paste(small, (300, 300))
    yield "mixed", data, combined


def status(res, data):
    if not res:
        return "0"
    if len(res) > 1:
        return "M"
    return "1" if res[0].text == data else "X"


w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow("version file single strict_single multi strict_multi".split())
v = version("zxing-cpp")
for name, data, im in inputs(Path(sys.argv[1])):
    out = []
    for api in [z.read_barcode, z.read_barcodes]:
        for fmt in [z.BarcodeFormat.QRCode, z.BarcodeFormat.QRCodeModel2]:
            a = api(im, formats=fmt, text_mode=z.TextMode.Plain)
            out.append(status([a] if a and api == z.read_barcode else a, data))
    w.writerow([v, name, *out])
