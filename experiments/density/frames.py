"""Phase 4I.4c shared fixtures. Each design has 38 conditions."""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv, sys, math
from PIL import Image, ImageFilter

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "mask-blur"))
from study import core, case, shift
from run import imprintqr

pitches = (200, 250, 275, 300, 350, 400, 500)
radii = (0, 55, 83, 120)
tags = (
    [f"p{p}r{r}" for p in pitches for r in radii]
    + ["w144", "w192"]
    + [f"a{p}r{r}" for p in (300, 400) for r in (83, 120)]
    + ["m250r83", "m300r83", "m300r120", "m400r120"]
)


def specs():
    def first(kind, n):
        return [i for i in range(3000, 5000) if case(i)[0] == kind][:n]

    for kind, n in (("long", 100), ("attendance", 50)):
        for i in first(kind, n):
            yield i, kind, 0
    for i in first("short", 20):
        for v in range(6, 11):
            yield i, "fixed", v
    for i in [142, 811, 877, 910, 1150, 1318]:
        yield i, "diagnostic", 0


def write(item):
    (i, group, version), folder = item
    family, data, label, style, colors = case(i)
    constraints = (
        dict(min_version=version, max_version=version, min_error_correction="H")
        if version
        else {}
    )
    q = imprintqr.generate(
        data, label.split("|"), colors=colors, background=style, **constraints
    )
    v, e, m = q.version, q.error_correction, q.mask
    key = f"{i}v{v}"
    plain = core._candidate_matrix(core._encode(data, v, e, m, "byte"), None)
    src = core._render(q.matrix, 8)
    matched = core._render(plain, 8)
    n = q.module_count + 8
    # Same subpixel translation across all versions of each payload.
    x, y = shift(i, 8 * 53)
    if folder:
        cache = {}
        for tag in tags:
            if tag.startswith("w"):
                size, r = int(tag[1:]), 83
            else:
                pitch, r = map(int, tag[1:].split("r"))
                size = math.ceil(pitch * n / 100)
            which = "p" if tag[0] == "w" else tag[0]
            if (which, size) not in cache:
                im = matched if which == "m" else src
                a, b = ((x % 1) - 0.5, (y % 1) - 0.5) if which == "a" else (x, y)
                cache[which, size] = im.resize(
                    (size, size), Image.Resampling.LANCZOS
                ).transform(
                    (size, size),
                    Image.Transform.PERSPECTIVE,
                    (1, 0, a, 0, 1, b, 0, 0),
                    Image.Resampling.BICUBIC,
                    fillcolor="white",
                )
            image = cache[which, size]
            if r:
                image = image.filter(ImageFilter.GaussianBlur(r / 100))
            image.save(folder / f"{key}-{tag}.png")
    return [
        key,
        i,
        group,
        len(data),
        label,
        style,
        "/".join(colors),
        v,
        e,
        m,
        n,
        x,
        y,
    ], data


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    items = list(specs())
    assert len(items) == 256 and len({case(i)[1] for i, g, v in items}) == 176
    if folder:
        folder.mkdir(exist_ok=True, parents=True)
        items = items[int(sys.argv[2]) :: 3]
    with ProcessPoolExecutor(4) as pool:
        records = list(pool.map(write, [(it, folder) for it in items]))
    if folder:
        (folder / "cases.tsv").write_text(
            "".join(
                f"{row[0]}-{t}.png\t{data}\n" for row, data in records for t in tags
            ),
            encoding="utf8",
        )
    else:
        with (root / "cases.csv").open("w") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(
                "key id group bytes label style colors version ec mask modules dx dy".split()
            )
            w.writerows(row for row, d in records)
