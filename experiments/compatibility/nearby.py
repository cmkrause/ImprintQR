"""Adaptive feasibility only. Never treat these selected examples as validation."""

from diagnose import design, moved, score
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


def search(job):
    i, k = job
    c = design(i, k)
    d = c["data"]
    base = int(history[i, "resilient"]["version"])
    ov = overlay(c)
    tested = 0
    best = None
    for v in (base, base + 1):
        for dx, dy in [
            (0, 0),
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
            (2, 0),
            (-2, 0),
            (0, 2),
            (0, -2),
        ]:
            options = []
            for m in range(8):
                raw = core._encode(d, v, "L", m, "byte")
                mat = moved(raw, ov, dy, dx)
                margin, words = damage(raw, mat, v, "L")
                if margin >= 1:
                    options.append((-margin, words, m, mat))
            for neg, words, m, mat in sorted(options):
                tested += 1
                if score(mat, d) != "111":
                    continue
                ims = [core._render(mat, s) for s in (4, 8, 16)]
                vals = [read(im, d) + check(im, d) for im in ims]
                count = sum(s.count("1") for s in vals)
                if best is None or count > best[0]:
                    best = (count, [i, k, v, dx, dy, m, -neg, words], ims, vals)
                if count == 36:
                    break
            if best and best[0] == 36:
                break
        if best and best[0] == 36:
            break
    if best is None:
        return [i, k, *([""] * 6), tested, *([""] * 12)]
    _, meta, ims, vals = best
    vals.extend(
        read(im, d) + check(im, d) for im in samples(ims[1], 70000 + i + 100 * k)
    )
    return [*meta, tested, *map("".join, zip(*vals))]


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool, (root / "nearby.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "id",
                "replica",
                "version",
                "dx",
                "dy",
                "mask",
                "margin",
                "words",
                "tested",
                *names,
                "quirc",
            ]
        )
        for row in pool.map(search, [(i, k) for i in (32, 35) for k in range(4)]):
            w.writerow(row)
            f.flush()
