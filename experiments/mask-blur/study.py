"""Reconstruct shared clean and blurred PNGs for both mobile readers."""

from pathlib import Path
import sys, csv
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
import numpy as np

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "mobile"))
from ablation import grid, case, core
from run import pictures


def sample_ids():
    yield from ((i, "diagnostic") for i in [142, 811, 877, 910])
    for start, family, limit, group in [
        (0, "long", 100, "development"),
        (1000, "long", 150, "long"),
        (1000, "attendance", 50, "attendance"),
    ]:
        found = 0
        for i in range(start, start + 4000):
            if i in (142, 811, 877, 910) or case(i)[0] != family:
                continue
            yield i, group
            found += 1
            if found == limit:
                break
        assert found == limit and i < 10000


def shift(i, width):
    # Match the second registration in resilience/sweep.py, including RNG consumption.
    rng = np.random.default_rng(12200 + 930000 + i)
    n = round(width / 8 * rng.uniform(2.35, 3.35))
    rng.uniform(-0.5, 0.5, 2)
    rng.normal(0, 25, (n, n, 1))
    return rng.uniform(-0.5, 0.5, 2)


def blur(src, n, offset):
    x, y = offset
    return (
        src.resize((n, n), Image.Resampling.LANCZOS)
        .transform(
            (n, n),
            Image.Transform.PERSPECTIVE,
            (1, 0, x, 0, 1, y, 0, 0),
            Image.Resampling.BICUBIC,
            fillcolor="white",
        )
        .filter(ImageFilter.GaussianBlur(0.83))
    )


def generate(item):
    i, folder = item
    row, data, imgs = pictures(i)
    v, e, current = row[5:8]
    records = []

    def save(tag, im):
        name = f"{i}-{tag}.png"
        im.save(folder / name)
        records.append(f"{name}\t{data}\n")

    offset = shift(i, imgs[0].width)
    for m in range(8):
        matrix, _ = grid(i, v, e, m)
        save(f"{m}-clean", core._render(matrix, 4))
        save(f"{m}-blur", blur(core._render(matrix, 8), 144, offset))
    for n in (192, 240):
        save(f"I-{n}", blur(imgs[0], n, offset))
    for arm, im in zip("NM", imgs[1:]):
        for n in (144, 192):
            save(f"{arm}-{n}", blur(im, n, offset))
    return "".join(records)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True, parents=True)
    ids = list(sample_ids())
    assert len({case(i)[1] for i, g in ids}) == 304
    j = int(sys.argv[2])
    with ProcessPoolExecutor(4) as pool:
        (folder / "cases.tsv").write_text(
            "".join(pool.map(generate, [(i, folder) for i, g in ids[j::2]])),
            encoding="utf8",
        )
