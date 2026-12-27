from search import *
from panel import names, read, samples
from extra import check


def records(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def key(r, proxy=False):
    return tuple(
        int(r[k])
        for k in (
            ["id", "proxyMask", "proxyX", "proxyY"]
            if proxy
            else ["id", "mask", "x", "y"]
        )
    )


def grid(job):
    i, m, x, y = job
    c = cases[i]
    r = history[i, "resilient"]
    raw = core._encode(c["data"], int(r["version"]), r["ec"], m, "byte")
    ov = overlay(c)
    mat = moved(raw, ov, y, x)
    w, h = ov.foreground.size
    for j in range(h):
        for k in range(w):
            pixel = mat[(len(mat) - h) // 2 + y + j][(len(mat) - w) // 2 + x + k]
            if ov.foreground.getpixel((k, j)):
                assert pixel == ov.colors.getpixel((k, j))
            elif ov.white_area.getpixel((k, j)):
                assert pixel == (255, 255, 255)
    return mat


def evaluate(job):
    i = job[0]
    d = cases[i]["data"]
    mat = grid(job)
    ims = [core._render(mat, s) for s in (4, 8, 16)]
    scores = [read(im, d) + check(im, d) for im in [*ims, *samples(ims[1], 70000 + i)]]
    return [*job, *map("".join, zip(*scores))]


baseline = [(i, int(history[i, "resilient"]["mask"]), 0, 0) for i in range(72)]
if __name__ == "__main__":
    wide = "--wide" in sys.argv
    jobs = sorted(
        {
            key(r, p)
            for r in records(root / ("wide.csv" if wide else "search.csv"))
            for p in ([False] if wide else [True, False])
        }
        - set(baseline)
        - ({key(r) for r in records(root / "checks.csv")} if wide else set())
    )
    with (root / ("widechecks.csv" if wide else "checks.csv")).open(
        "w"
    ) as f, ProcessPoolExecutor(4) as pool:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "mask", "x", "y", *names, "quirc"])
        for row in pool.map(evaluate, jobs):
            w.writerow(row)
            f.flush()
