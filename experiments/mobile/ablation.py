"""Separate changes in reserved cells from changes in data and parity cells."""

import sys, csv
from pathlib import Path
from PIL import ImageOps

root = Path(__file__).resolve().parent
sys.path[:0] = [str(root.parent / k) for k in ("paired", "resilience")]
from run import case, core
from sweep import samples
from imprintqr.damage import layout


def grid(i, v, e, m):
    _, data, label, style, colors = case(i)
    raw = core._encode(data, v, e, m, "byte")
    overlay = core._make_text_overlay(
        tuple(map(core._text_bitmap, label.split("|"))),
        core._normalize_colors(colors, len(colors)),
        style,
    )
    return core._candidate_matrix(raw, overlay), core._candidate_matrix(raw, None)


def records():
    prior = list(csv.DictReader((root.parent / "paired/reads.csv").open()))
    js = list(csv.DictReader((root.parent / "paired/parity.csv").open()))
    for r in csv.DictReader((root / "parity.csv").open()):
        i = int(r["id"])
        p = prior[i]
        v, e, m = int(p["imver"]), p["ec"], int(p["mask"])
        if i in (142, 811, 877, 910):
            full, plain = grid(i, v, e, m)
            positions = set(layout(v, e)[0])
            n = len(full)
            changes = {
                (y, x) for y in range(n) for x in range(n) if full[y][x] != plain[y][x]
            } - positions
            assert all(max(abs(y - n // 2), abs(x - n // 2)) <= 2 for y, x in changes)
            print(i, len(changes))
            for part in ("both", "alignment", "stream", "neither"):
                g = [
                    [
                        (
                            full[y][x]
                            if (
                                part == "both"
                                or part
                                == ("stream" if (y, x) in positions else "alignment")
                            )
                            else plain[y][x]
                        )
                        for x in range(n)
                    ]
                    for y in range(n)
                ]
                for s in (3, 4, 5, 8):
                    yield i, f"{part}-{s}", core._render(g, s)
            for border in range(1, 9):
                yield i, f"pad-{border}", ImageOps.expand(
                    core._render(full, 4), border, fill="white"
                )
        old = js[i]
        previous = (int(old["version"]), old["ec"], int(old["mask"]))
        revised = (int(r["py_v"]), r["py_ec"], int(r["py_mask"]))
        if previous != revised:
            for tag, spec in (("before", previous), ("after", revised)):
                g = grid(i, *spec)[0]
                yield i, f"{tag}-clean", core._render(g, 4)
                for j, im in enumerate(samples(core._render(g, 8), 930000 + i)):
                    if j in (8, 9, 10, 15):
                        yield i, f"{tag}-{j}", im


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "cases.tsv").open("w", encoding="utf8") as f:
        for i, tag, im in records():
            file = f"{i}-{tag}.png"
            im.save(folder / file)
            print(file, case(i)[1], sep="\t", file=f)
