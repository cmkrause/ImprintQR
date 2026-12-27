"""Replay bounded policies and independently audit unused integer scales."""

from strict import (
    core,
    load,
    accepts,
    root,
    decode,
    zx,
    Image,
    io,
    csv,
    json,
    ProcessPoolExecutor,
)
from collections import Counter

cases = list(map(json.loads, (root / "development.jsonl").read_text().splitlines()))


def pick(g, limit, reader="both", cap=3):
    for r in g:
        if int(r["growth"]) <= cap and accepts(r, limit, reader):
            return r
    raise core.GenerationError("No verified symbol within the size and reserve limits")


def audit(r):
    i = int(r["id"])
    c = cases[i]
    v = int(r["version"])
    m = int(r["mask"])
    ink = core.TextImprint(c["imprint"], c["colors"], c["background"])
    overlay = core._make_text_overlay(
        tuple(core._text_bitmap(t) for t in ink.text),
        ink.colors,
        {"block": "box", "lines": "boxes", "outline": "outline"}[ink.background],
    )
    mat = core._candidate_matrix(
        core._encode(c["data"], v, r["ec"], m, "byte"), overlay
    )
    result = core.QRResult(
        tuple(map(tuple, mat)),
        c["data"],
        ink,
        v,
        r["ec"],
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
    for scale in (7, 9, 11, 13, 14, 15):
        with Image.open(io.BytesIO(result.to_png(scale=scale))) as im:
            images.append(im.convert("RGB"))
    return [
        i,
        v,
        r["ec"],
        m,
        "".join(zx(im, c["data"]) for im in images),
        decode(images, c["data"]),
    ]


def key(r):
    return tuple(r[k] for k in ("id", "version", "ec", "mask"))


if __name__ == "__main__":
    import sys

    rows = load("strict.csv")
    groups = [[r for r in rows if int(r["id"]) == i] for i in range(216)]
    assert all(groups)
    unique = {}
    for limit in range(3):
        selected = []
        for g in groups:
            try:
                selected.append(pick(g, limit))
            except core.GenerationError:
                continue
        print(
            "reserve",
            limit,
            "growth",
            Counter(r["growth"] for r in selected),
            "different EC",
            sum(r["ec"] != groups[int(r["id"])][0]["ec"] for r in selected),
        )
        for cap in (0, 1, 2, 3):
            count = 0
            for g in groups:
                try:
                    pick(g, limit, cap=cap)
                except core.GenerationError:
                    count += 1
            print("cap", cap, "rejected", count)
        print(
            "tiny failures",
            [
                sum(any(r[k][j] != "1" for k in ("zx", "js")) for r in selected)
                for j in range(2)
            ],
        )
        for reader in ("js", "zx"):
            alone = [
                pick(g, limit, reader)
                for g in groups
                if any(accepts(r, limit, reader) for r in g)
            ]
            print(
                reader,
                "alone misses",
                [(r["id"], r["mask"]) for r in alone if not accepts(r, limit, "both")],
            )
        unique.update({key(r): r for r in selected})
    print(
        "grids",
        len(rows),
        "selected",
        len(unique),
        "wrong",
        sum((r["zx"] + r["js"]).count("X") for r in rows),
    )
    print(
        "no guard dual misses on first",
        [
            (g[0]["id"], g[0]["weakest"], g[0]["js"], g[0]["zx"])
            for g in groups
            if not accepts(g[0], -100, "both")
        ],
    )
    if "--audit" in sys.argv:
        with ProcessPoolExecutor(6) as pool, (root / "strict-audit.csv").open("w") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["id", "version", "ec", "mask", "zx", "js"])
            w.writerows(pool.map(audit, unique.values()))
    audits = load("strict-audit.csv")
    assert set(map(key, audits)) == set(unique)
    print("audit misses", [r for r in audits if r["zx"] + r["js"] != "1" * 12])
