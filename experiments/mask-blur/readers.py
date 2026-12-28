"""Supplementary coverage. Never used to choose the mobile ranking rule."""

from study import root, case
from pathlib import Path
import sys, csv
from PIL import Image
from concurrent.futures import ProcessPoolExecutor


def scan(task):
    import panel
    from extra import check

    folder, name, data = task
    with Image.open(folder / name) as im:
        reads = panel.read(im, data) + check(im, data)
    assert len(reads) == 12 and set(reads) <= set("10EX")
    return name, reads


if __name__ == "__main__":
    todo = []
    for folder in map(Path, sys.argv[1:]):
        for line in (folder / "cases.tsv").read_text().splitlines():
            name, data = line.split("\t")
            assert data == case(int(name.split("-")[0]))[1]
            todo.append((folder, name, data))
    assert len(todo) == len({name for _, name, d in todo}) == 6688
    with ProcessPoolExecutor(4) as pool, (root / "readers.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["file", "reads"])
        for row in pool.map(scan, todo, chunksize=8):
            w.writerow(row)
