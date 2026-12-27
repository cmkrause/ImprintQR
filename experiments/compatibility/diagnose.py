"""Mechanism probes at eight pixels per module. No search in the library."""

from panel import (
    cases,
    core,
    damage,
    overlay,
    zbar,
    ZBarSymbol,
    cv2,
    np,
    root,
    csv,
    ProcessPoolExecutor,
)
from qrcode.util import pattern_position
import scoring
from qrcode.exceptions import DataOverflowError
import random


def design(i, k):
    c = cases[i]
    token = {32: "QNB5KXPE", 35: "3DNT7XP3"}[i]
    rng = random.Random(500 * i + k)
    return (
        dict(
            c,
            data=c["data"].replace(
                token, "".join(rng.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=8))
            ),
        )
        if k
        else c
    )


def moved(raw, ov, dy=8, dx=0):
    mat = core._candidate_matrix(raw, None)
    w, h = ov.foreground.size
    x0, y0 = (len(mat) - w) // 2 + dx, (len(mat) - h) // 2 + dy
    for y in range(h):
        for x in range(w):
            if ov.foreground.getpixel((x, y)):
                mat[y + y0][x + x0] = ov.colors.getpixel((x, y))
            elif ov.white_area.getpixel((x, y)):
                mat[y + y0][x + x0] = (255, 255, 255)
    return mat


def score(mat, d):
    im = core._render(mat, 8)
    vals = [r.data for r in zbar(im, symbols=[ZBarSymbol.QRCODE])]
    s = "1" if vals == [d.encode()] else "X" if vals else "0"
    for detector in [cv2.QRCodeDetector(), cv2.QRCodeDetectorAruco()]:
        try:
            value, points, _ = detector.detectAndDecode(
                cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
            )
            s += (
                "1"
                if value == d
                else "X" if value else "D" if points is not None else "0"
            )
        except cv2.error:
            s += "E"
        except UnicodeError:
            s += "X"
    return s


def probe(job):
    i, k, v, ec = job
    c = design(i, k)
    ov = overlay(c)
    rows = []
    for m in range(8):
        try:
            raw = core._encode(c["data"], v, ec, m, "byte")
        except DataOverflowError:
            break
        mat = core._candidate_matrix(raw, ov)
        center = len(mat) // 2
        plain = core._candidate_matrix(raw, None)
        isolated = [row[:] for row in plain]
        flips = 0
        if center in pattern_position(v):
            for y in range(center - 2, center + 3):
                for x in range(center - 2, center + 3):
                    flips += scoring._is_dark(mat[y][x]) != bool(raw[y][x])
                    isolated[y][x] = mat[y][x]
        variants = {"center": mat}
        if ec == "L":
            variants.update(plain=plain, shift=moved(raw, ov))
            if flips:
                variants["isolated"] = isolated
        for kind, grid in variants.items():
            rows.append(
                [
                    i,
                    k,
                    v,
                    ec,
                    m,
                    kind,
                    flips,
                    *damage(raw, grid, v, ec),
                    score(grid, c["data"]),
                ]
            )
    return rows


if __name__ == "__main__":
    jobs = [
        (i, k, v, ec)
        for i, start in [(32, 7), (35, 11)]
        for k in range(4)
        for v in sorted({*range(start, start + 4), 14})
        for ec in "LMQH"
    ]
    with ProcessPoolExecutor(6) as pool, (root / "diagnosis.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "id replica version ec mask variant centerFlips margin words scores".split()
        )
        for rows in pool.map(probe, jobs):
            w.writerows(rows)
            f.flush()
