"""Factor central alignment changes separately from the other imprint changes."""

import sys, csv
from pathlib import Path
from PIL import Image, ImageFilter, ImageOps

root = Path(__file__).resolve().parent
old = root.parent / "density"
sys.path[:0] = [str(old), str(root.parent / "mask-blur")]
from study import grid, case, core, blur
from imprintqr.damage import layout

rows = {r["key"]: r for r in csv.DictReader((old / "cases.csv").open())}


def original(r):
    return grid(int(r["id"]), int(r["version"]), r["ec"], int(r["mask"]))


def render(g, r, tag):
    if tag == "native":
        return core._render(g, 4)
    n = int(r["modules"])
    src = core._render(g, 8)
    x, y = float(r["dx"]), float(r["dy"])
    if tag == "moderate":
        return blur(src, 3 * n, (x, y))
    assert tag == "strong"
    size = 4 * n
    return (
        src.resize((size, size), Image.Resampling.LANCZOS)
        .transform(
            (size, size),
            Image.Transform.PERSPECTIVE,
            (1, 0, x, 0, 1, y, 0, 0),
            Image.Resampling.BICUBIC,
            fillcolor="white",
        )
        .filter(ImageFilter.GaussianBlur(1.2))
    )


def arms(r):
    full, plain = original(r)
    n = len(full)
    c = n // 2
    stream = set(layout(int(r["version"]), r["ec"])[0])
    center = {(y, x) for y in range(c - 2, c + 3) for x in range(c - 2, c + 3)}
    assert not center.intersection(stream)
    assert all(
        plain[y][x] == ((255,) * 3 if max(abs(y - c), abs(x - c)) == 1 else (0,) * 3)
        for y, x in center
    )
    outside = {
        (y, x) for y in range(n) for x in range(n) if full[y][x] != plain[y][x]
    } - center
    assert outside <= stream
    restored = [list(row) for row in full]
    alone = [list(row) for row in plain]
    for y, x in center:
        restored[y][x] = plain[y][x]
        alone[y][x] = full[y][x]
    return {"full": full, "plain": plain, "restored": restored, "alone": alone}


def images():
    for key, r in rows.items():
        if int(r["version"]) < 7:
            continue
        for tag, g in arms(r).items():
            yield key, tag + "-native", render(g, r, "native")
            if tag in ("restored", "alone"):
                for level in ("moderate", "strong"):
                    yield key, tag + "-" + level, render(g, r, level)
        if r["group"] == "diagnostic" or key in (
            "3057v7",
            "3108v7",
            "3204v8",
            "3002v8",
            "3092v8",
            "3273v8",
            "3270v10",
        ):
            full, _ = original(r)
            im = core._render(full, 4)
            for k in (90, 180, 270):
                yield key, f"rotate{k}", im.rotate(k)
            for k in (1, 2, 3, 4):
                yield key, f"pad{k}", ImageOps.expand(im, k, fill="white")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "cases.tsv").open("w", encoding="utf8") as f:
        for key, tag, im in images():
            name = f"{key}-{tag}.png"
            im.save(folder / name)
            print(name, case(int(rows[key]["id"]))[1], sep="\t", file=f)
