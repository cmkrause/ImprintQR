"""Verify shipping generators against development choices and real exports."""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv, json, io, sys
from PIL import Image
from imprintqr import generate
from sweep import decode, zx

root = Path(__file__).parent
folder = Path("build/production")
folder.mkdir(exist_ok=True, parents=True)
cases = list(map(json.loads, (root / "development.jsonl").read_text().splitlines()))
expected = {}
with (root / "strict.csv").open() as f:
    for r in csv.DictReader(f):
        if int(r["weakest"]) >= 1 and r["zx"][2:] == r["js"][2:] == "11111111":
            expected.setdefault(
                int(r["id"]),
                [
                    int(r["version"]),
                    r["ec"],
                    int(r["mask"]),
                    int(r["weakest"]),
                    int(r["words"]),
                ],
            )


def run(c):
    i = c["id"]
    q = generate(**{k: c[k] for k in ["data", "imprint", "colors", "background"]})
    choice = [
        q.version,
        q.error_correction,
        q.mask,
        q.diagnostics.weakest_margin,
        q.diagnostics.damaged_codewords,
    ]
    (folder / f"py{i}.json").write_text(json.dumps(choice))
    (folder / f"py{i}.png").write_bytes(q.to_png())
    (folder / f"py{i}.svg").write_text(q.to_svg())


def check(c):
    import cairosvg

    i = c["id"]
    images = []
    for lang in ["py", "js"]:
        assert json.loads((folder / f"{lang}{i}.json").read_text()) == expected[i], (
            lang,
            i,
        )
        images.append(Image.open(folder / f"{lang}{i}.png").convert("RGB"))
        svg = (folder / f"{lang}{i}.svg").read_bytes()
        images.append(
            Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg))).convert("RGB")
        )
    assert all(
        im.size == images[0].size and im.tobytes() == images[0].tobytes()
        for im in images
    ), i
    assert zx(images[0], c["data"]) == "1" and decode(images[:1], c["data"]) == "1", i


if __name__ == "__main__":
    assert len(cases) == len(expected) == 216
    with ProcessPoolExecutor(5) as pool:
        list(pool.map(check if "--check" in sys.argv else run, cases))
