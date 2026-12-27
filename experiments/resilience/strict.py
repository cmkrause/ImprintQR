"""Phase 3E.4c.2 development experiment. Run from repository root."""

import csv, json, io
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from structure import measure, root
from sweep import core, decode, zx

SCALES = (1, 2, 3, 4, 5, 6, 8, 10, 12, 16)


def load(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


original = load("masks.csv")
for r, d in zip(original, load("damage.csv"), strict=True):
    assert (r["id"], r["mask"]) == (d["id"], d["mask"])
    r.update(d)


def accepts(r, limit, reader):
    if int(r["weakest"]) < limit:
        return False
    return all(
        r[k][2:] == "1" * 8 for k in (("zx", "js") if reader == "both" else [reader])
    )


def test(c):
    i = c["id"]
    start = original[8 * i]
    v0 = int(start["version"])
    ink = core.TextImprint(c["imprint"], c["colors"], c["background"])
    overlay = core._make_text_overlay(
        tuple(core._text_bitmap(t) for t in ink.text),
        ink.colors,
        {"block": "box", "lines": "boxes", "outline": "outline"}[ink.background],
    )
    out = []
    for v in range(v0, min(40, v0 + 3) + 1):
        levels = (
            [start["ec"]]
            if v == v0
            else core._EC_LEVELS[: core._EC_LEVELS.index(start["ec"]) + 1]
        )
        for ec in levels:
            candidates = []
            for m in range(8):
                try:
                    raw = core._encode(c["data"], v, ec, m, "byte")
                except core.DataOverflowError:
                    break
                mat = core._candidate_matrix(raw, overlay)
                if v == v0:
                    r = original[8 * i + m]
                    assert int(r["penalty"]) == core._mask_penalty(mat)
                else:
                    r = measure(
                        c,
                        dict(
                            id=i,
                            version=v,
                            ec=ec,
                            mask=m,
                            penalty=core._mask_penalty(mat),
                        ),
                        overlay,
                    )
                candidates.append((-int(r["weakest"]), int(r["words"]), m, mat))
            for neg, words, m, mat in sorted(candidates):
                if out and any(accepts(a, max(0, -neg), "both") for a in out):
                    break
                n = len(mat)
                w, h = overlay.foreground.size
                for x in range(w):
                    for y in range(h):
                        if overlay.foreground.getpixel((x, y)):
                            rgb = overlay.colors.getpixel((x, y))
                        elif overlay.white_area.getpixel((x, y)):
                            rgb = (255, 255, 255)
                        else:
                            continue
                        assert mat[(n - h) // 2 + y][(n - w) // 2 + x] == rgb
                result = core.QRResult(
                    tuple(map(tuple, mat)),
                    c["data"],
                    ink,
                    v,
                    ec,
                    m,
                    1,
                    "resilient",
                    "byte",
                    1,
                    40,
                    "L",
                    core.Diagnostics(1, None),
                )
                images = []
                for scale in SCALES:
                    with Image.open(io.BytesIO(result.to_png(scale=scale))) as image:
                        assert image.size == ((n + 8) * scale,) * 2
                        images.append(image.convert("RGB"))
                row = dict(
                    id=i,
                    growth=v - v0,
                    version=v,
                    ec=ec,
                    mask=m,
                    weakest=-neg,
                    words=words,
                    zx="".join(zx(im, c["data"]) for im in images),
                    js=decode(images, c["data"]),
                )
                out.append(row)
                if accepts(row, 2, "both"):
                    return out
    return out


if __name__ == "__main__":
    cases = list(map(json.loads, (root / "development.jsonl").read_text().splitlines()))
    assert len(cases) == 216
    with ProcessPoolExecutor(6) as pool, (root / "strict.csv").open("w") as f:
        for i, g in enumerate(pool.map(test, cases)):
            if i == 0:
                writer = csv.DictWriter(f, g[0].keys(), lineterminator="\n")
                writer.writeheader()
            writer.writerows(g)
            f.flush()
