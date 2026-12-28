"""Check the narrower format across 4I.4c and verify shared controls pixel for pixel."""

from probes import old, root, rows, original, render
import frames, csv, tempfile
from pathlib import Path
from PIL import Image
import zxingcpp as z
from concurrent.futures import ProcessPoolExecutor

prior = {r["file"]: r["reads"][0] for r in csv.DictReader((old / "panel.csv").open())}


def check(item):
    result = []
    with tempfile.TemporaryDirectory() as tmp:
        row, data = frames.write((item, Path(tmp)))
        key = row[0]
        r = rows[key]
        assert int(r["mask"]) == row[9]
        full, plain = original(r)
        for t in frames.tags:
            name = f"{key}-{t}.png"
            with Image.open(Path(tmp) / name) as im:
                if int(r["version"]) >= 7 and t in (
                    "p300r83",
                    "p400r120",
                    "m300r83",
                    "m400r120",
                ):
                    other = render(
                        full if t[0] == "p" else plain,
                        r,
                        "moderate" if t.endswith("83") else "strong",
                    )
                    assert im.size == other.size and im.tobytes() == other.tobytes()
                hit = z.read_barcode(
                    im, formats=z.BarcodeFormat.QRCodeModel2, text_mode=z.TextMode.Plain
                )
                status = "0" if hit is None else "1" if hit.text == data else "X"
                result.append((name, prior[name], status))
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as pool, (root / "model2.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["file", "archived", "model2"])
        for group in pool.map(check, frames.specs()):
            w.writerows(group)
