from diagnose import design, moved
from panel import (
    core,
    overlay,
    history,
    samples,
    read,
    root,
    csv,
    names,
    damage,
    ProcessPoolExecutor,
)
from extra import check


def compare(job):
    i, k = job
    c = design(i, k)
    d = c["data"]
    r = history[i, "resilient"]
    base = int(r["version"])
    out = []
    for v, ec, dy in [
        (base, "L", 0),
        (14, "M", 0),
        (max(9, base), "L", 8),
        (base, "L", 2),
        (base, "L", -2),
    ]:
        options = []
        for mask in range(8):
            raw = core._encode(d, v, ec, mask, "byte")
            mat = moved(raw, overlay(c), dy)
            margin, words = damage(raw, mat, v, ec)
            if margin >= 1:
                options.append((-margin, words, mask, mat))
        if not options:
            continue
        neg, words, mask, mat = min(options)
        ims = [core._render(mat, s) for s in (4, 8, 16)]
        scores = [
            read(im, d) + check(im, d)
            for im in [*ims, *samples(ims[1], 70000 + i + 100 * k)]
        ]
        out.append([i, k, v, ec, dy, mask, -neg, words, *map("".join, zip(*scores))])
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool, (root / "alternatives.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "id",
                "replica",
                "version",
                "ec",
                "dy",
                "mask",
                "margin",
                "words",
                *names,
                "quirc",
            ]
        )
        for rows in pool.map(compare, [(i, k) for i in (32, 35) for k in range(4)]):
            w.writerows(rows)
            f.flush()
