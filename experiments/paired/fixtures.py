"""Render the primary inputs for optional platform tests, without decoder dependencies."""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from run import pictures
import sys


def write(item):
    folder, i = item
    row, data, images = pictures(i)
    records = []
    for arm, image in zip("INM", images):
        if image is None:
            continue
        name = f"{i}-{arm}.png"
        image.resize((image.width // 2,) * 2, Image.Resampling.NEAREST).save(
            folder / name
        )
        records.append(f"{name}\t{data}\n")
    return "".join(records)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        (folder / "cases.tsv").write_text(
            "".join(pool.map(write, [(folder, i) for i in range(1000)])),
            encoding="utf8",
        )
