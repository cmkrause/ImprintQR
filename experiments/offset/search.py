from pathlib import Path
import sys, csv, time, json
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "compatibility"))
from panel import cases, history, core, overlay, damage
from diagnose import moved, score
import cv2, numpy as np
from pyzbar.pyzbar import decode, ZBarSymbol


def accepted(mat, d):
    for size in [8, 4, 16]:
        im = core._render(mat, size)
        if [r.data for r in decode(im, symbols=[ZBarSymbol.QRCODE])] != [d.encode()]:
            return False
        bgr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
        for det in (cv2.QRCodeDetector(), cv2.QRCodeDetectorAruco()):
            try:
                if det.detectAndDecode(bgr)[0] != d:
                    return False
            except (cv2.error, UnicodeError):
                return False
    return True


root = Path(__file__).resolve().parent
points = sorted(
    [(x, y) for x in range(-3, 4) for y in range(-3, 4) if x * x + y * y <= 9],
    key=lambda p: sum(t * t for t in p),
)
plans = {"center": [(0, 0)]}
for r in range(1, 4):
    for kind in ["axis", "disk"]:
        plans[kind + str(r)] = [
            (x, y)
            for x, y in points
            if x * x + y * y <= r * r and (kind == "disk" or not x * y)
        ]


def run(i):
    wide = "--wide" in sys.argv
    c = cases[i]
    d = c["data"]
    a = history[i, "resilient"]
    v = int(a["version"])
    ec = a["ec"]
    n = 17 + 4 * v
    ov = overlay(c)
    w, h = ov.foreground.size
    start = time.perf_counter()
    raws = list(core._masks(d, v, ec, "byte"))
    encode = time.perf_counter() - start
    pool = {}
    cost = {}
    for x, y in points:
        start = time.perf_counter()
        left = (n - w) // 2 + x
        top = (n - h) // 2 + y
        options = []
        if min(left, top, n - left - w, n - top - h) >= 0:
            for m, raw in enumerate(raws):
                grid = moved(raw, ov, y, x)
                margin, words = damage(raw, grid, v, ec)
                if margin >= 1:
                    options.append((-margin, words, m, x, y))
        pool[x, y] = sorted(options)
        cost[x, y] = time.perf_counter() - start
    base = next(q for q in pool[0, 0] if q[2] == int(a["mask"]))
    assert moved(raws[base[2]], ov, 0) == core._candidate_matrix(raws[base[2]], ov)
    cache = {}

    def passes(q):
        if q not in cache:
            _, _, m, x, y = q
            mat = moved(raws[m], ov, y, x)
            cache[q] = accepted(mat, d) if wide else score(mat, d) == "111"
        return cache[q]

    rows = []
    for name, plan in plans.items():
        choices = [base] + [
            q
            for p in plan
            for q in pool[p]
            if q != base and (wide or p == (0, 0) or q == pool[p][0])
        ]
        pick = next((q for q in choices if passes(q)), base)
        proxy = next(
            (q for q in choices if q[0] <= base[0] - 2 and q[1] <= base[1]), base
        )
        rows.append(
            [
                i,
                name,
                round(1000 * (encode + sum(cost[p] for p in plan)), 3),
                int(passes(pick)),
                *(pick[2:]),
                *(proxy[2:]),
            ]
        )
    return rows


if __name__ == "__main__":
    with (root / ("wide.csv" if "--wide" in sys.argv else "search.csv")).open(
        "w"
    ) as f, ProcessPoolExecutor(4) as pool:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("id policy ms passed mask x y proxyMask proxyX proxyY".split())
        for batch in pool.map(run, range(72)):
            w.writerows(batch)
            f.flush()
