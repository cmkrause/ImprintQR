"""Run three concurrent development studies on a local inputs.csv. No network."""

import csv, sys, time, math, io
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageFilter
import numpy as np, cv2, qrcode
from qrcode.util import QRData, length_in_bits
from pyzbar.pyzbar import decode, ZBarSymbol
from imprintqr import core as c

cv2.setNumThreads(1)
levels = "LMQH"
labels = [
    "MENU",
    "JOIN",
    "TEST",
    "2027",
    "CHECK|IN",
    "GET|INFO",
    "GEOG|001",
    "TRAIL|MAP",
]
colors = ["#202020", "#0054a4", "#f58220", "#1b4840"]
styles = ["block", "lines", "outline"]
detector = cv2.QRCodeDetector()


@lru_cache(32)
def optimal(s, version, modes):
    # Costs include mode and character count for every segment.
    table = [(0, ())]
    for j in range(1, len(s) + 1):
        choices = []
        for m in modes:
            head = 4 + length_in_bits(m, version)
            for i in range(j - 1, -1, -1):
                if m == 1 and not s[i].isdigit():
                    break
                if (
                    m == 2
                    and s[i] not in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
                ):
                    break
                n = j - i
                if n >= 1 << (head - 4):
                    break
                bits = (
                    (10 * n + 2) // 3
                    if m == 1
                    else (11 * n + 1) // 2 if m == 2 else 8 * n
                )
                choices.append(
                    (table[i][0] + head + bits, table[i][1] + ((m, s[i:j]),))
                )
        table.append(min(choices, key=lambda t: (t[0], len(t[1]), t[1])))
    return table[-1]


def read(im, s):
    a = c._decodes_exactly(im, s)
    z = decode(im, symbols=[ZBarSymbol.QRCODE])
    b = z[0].data if z else b""
    try:
        d = detector.detectAndDecode(np.asarray(im.convert("L")))[0]
    except (cv2.error, UnicodeError):
        d = ""
    return (
        str(int(a))
        + ("1" if b == s.encode() else "X" if b else "0")
        + ("1" if d == s else "X" if d else "0")
    )


def frame(img, w, blur=0.83, shift=0):
    k = img.width / w
    return img.transform(
        (w, w),
        Image.Transform.AFFINE,
        (k, 0, -shift * k, 0, k, -shift * k),
        Image.Resampling.BICUBIC,
        fillcolor="white",
    ).filter(ImageFilter.GaussianBlur(blur))


def study(t):
    phase, uid, src, s, art = t
    idx = int(uid[:8], 16)
    label = labels[idx % 4 + 4 * art]
    style = styles[(idx // 4 + art) % 3]
    color = colors[(idx // 12 + art) % 4]
    start = time.perf_counter()
    try:
        q = c.generate(s, label.split("|"), colors=color, background=style)
    except (c.GenerationError, c.CapacityError):
        return [[uid, src, len(s), art, label, style, color, phase, "failed"]]
    ms = lambda a: round((time.perf_counter() - a) * 1000, 2)
    elapsed = ms(start)
    v, e = q.version, q.error_correction
    ov = c._make_text_overlay(
        tuple(c._text_bitmap(x) for x in q.imprint.text), q.imprint.colors, style
    )
    base = (
        (-q.diagnostics.weakest_margin, q.diagnostics.damaged_codewords, q.mask),
        q.matrix,
    )
    out = []

    def record(name, V, E, best, timing=0, count=0, eligible=0, save=False):
        rank, mat = best
        img = c._render(mat, 8, 4)
        clean = c._render(mat, 4, 4)
        n = 25 + 4 * V
        imgs = [clean, frame(img, 144), frame(img, 192), frame(img, 3 * n)]
        if phase == "render":
            imgs.extend(
                [
                    frame(img, 144, 0.83, 0.5),
                    frame(img, 192, 0.83, 0.5),
                    frame(img, n * 4),
                    frame(img, n * 3, 1.2),
                    frame(img, n * 4, 1.2),
                    frame(img, n * 4, 1.2, 0.5),
                    clean.rotate(90),
                    clean.rotate(180),
                    img.resize((144, 144), Image.Resampling.LANCZOS).filter(
                        ImageFilter.GaussianBlur(0.83)
                    ),
                ]
            )
        if save:
            path = Path("frames") / f"{uid}-{art}-{name}"
            path.mkdir(parents=True, exist_ok=True)
            for j, im in enumerate(imgs[:4]):
                im.save(path / f"{j}.png")
        out.append(
            [
                uid,
                src,
                len(s),
                art,
                label,
                style,
                color,
                phase,
                name,
                V,
                E,
                rank[2],
                -rank[0],
                rank[1],
                timing,
                count,
                eligible,
                *[read(im, s) for im in imgs],
            ]
        )

    if phase == "render":
        record("base", v, e, base, elapsed, save=True)
        raw = c._encode(s, v, e, q.mask, "byte")
        record("plain", v, e, ((0, 0, q.mask), c._candidate_matrix(raw, None)))
        return out
    single = ((4, s),)

    def find(seg, V, E):
        qr = qrcode.QRCode(
            version=V,
            border=0,
            error_correction=getattr(qrcode.constants, "ERROR_CORRECT_" + E),
        )
        for m, x in seg:
            qr.add_data(QRData(x.encode(), mode=m))
        pool = []
        for mask in range(8):
            try:
                qr.makeImpl(False, mask)
            except c.DataOverflowError:
                return None, 0, 0
            raw = qr.modules
            mat = c._candidate_matrix(raw, ov)
            if mat is None:
                continue
            margin, words = c.damage(raw, mat, V, E)
            if margin < 1:
                continue
            if color == "#f58220" and any(
                c.damage(raw, mat, V, E, t)[0] < 1 for t in (96000, 160000)
            ):
                continue
            pool.append(((-margin, words, mask), mat))
        for rank, mat in sorted(pool):
            if c._verified(mat, s, 16, 4, True, {}, rank[2]):
                return (rank, mat), 8, len(pool)
        return None, 8, len(pool)

    if phase == "encode":
        start = time.perf_counter()
        bestbits, opt = optimal(s, v, (1, 2, 4))
        mixed = optimal(s, v, (1, 4))[1]
        segs = {"opt": opt, "numeric": mixed}
        for r in (1, 2, 3):
            pos = len(s) * r // 4
            segs["split" + str(r)] = ((4, s[:pos]), (4, s[pos:]))
        seen = {single}
        best = base
        win = "base"
        total = ms(start)
        count = eligible = 0
        variants = []
        for key, seg in segs.items():
            if seg in seen:
                continue
            seen.add(seg)
            start = time.perf_counter()
            res, n, k = find(seg, v, e)
            dt = ms(start)
            total += dt
            count += n
            eligible += k
            if res:
                variants.append((key, res, dt, n, k))
                if res[0][:2] < best[0][:2]:
                    best = res
                    win = key
        for key, res, dt, n, k in variants:
            record(key, v, e, res, dt, n, k)
        record("pool_" + win, v, e, best, round(total, 2), count, eligible, True)
    else:
        options = []
        total = 0
        for V in range(max(1, v - 1), min(40, v + 2) + 1):
            for E in levels:
                if (V, E) == (v, e):
                    continue
                start = time.perf_counter()
                res, n, k = find(single, V, E)
                dt = ms(start)
                total += dt
                if res:
                    options.append((V, E, res, dt, n, k))
        for V, E, res, dt, n, k in options:
            record(f"v{V}{E}", V, E, res, dt, n, k)
        # Only grow by one, never reduce correction, require at least two extra spare words.
        ok = [
            x
            for x in options
            if x[0] == v + 1
            and levels.index(x[1]) >= levels.index(e)
            and x[2][0][0] <= base[0][0] - 2
        ]
        V, E, res, *_ = (
            min(ok, key=lambda x: (x[2][0], -levels.index(x[1])))
            if ok
            else (v, e, base)
        )
        record("grow", V, E, res, round(total, 2), save=True)
    return out


if __name__ == "__main__":
    inputs = list(csv.reader(open("inputs.csv")))
    header = "id source bytes art label style color phase name v ec mask spare words ms masks eligible clean w144 w192 p3 shift144 shift192 p4 strong3 strong4 shiftStrong4 r90 r180 lanczos144".split()
    with ProcessPoolExecutor(int(sys.argv[1])) as pool, open("trial.csv", "w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        tasks = [
            (phase, *row, art)
            for row in inputs
            for art in range(2)
            for phase in ("render", "encode", "grid")
        ]
        for rows in pool.map(study, tasks):
            for row in rows:
                writer.writerow(row + [""] * (len(header) - len(row)))
            f.flush()
