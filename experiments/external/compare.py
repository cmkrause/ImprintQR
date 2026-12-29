"""Reuse OpenQR work() including the precise random draw order, geometry and codecs."""

from pathlib import Path
from multiprocessing import Pool
from types import SimpleNamespace
import sys, csv, cv2, run
from PIL import Image


def init():
    cv2.setNumThreads(1)
    run._init()


def compare(args):
    root, idx, url, condition = args
    replies = []
    for arm in "IMN":
        img = Image.open(root / f"{idx}-{arm}.png").convert("RGB")
        n = img.width // 16 - 8
        assert img.width == img.height == 16 * (n + 8)
        sym = SimpleNamespace(n=n, version=(n - 17) // 4)
        run.render_cell = lambda c: (sym, img, 21, url)
        dec = run._DEC

        def scan(bgr, expect):
            results = dec.all(bgr, expect)
            replies.append(
                "".join("1" if r.success else "X" if r.text else "0" for r in results)
            )
            return results

        if condition == "clean":
            from degrade import degrade

            scan(degrade(img, n, 4, 4), url)
        else:
            run._DEC = SimpleNamespace(all=scan)
            ppm = 192 / (n + 8) if condition == "w192" else int(condition[1:])
            cell = dict(
                run.BASE,
                exp="external",
                cid=f"{17440000+idx*1000+conditions.index(condition)*100:08x}",
                ppm=ppm,
            )
            try:
                run.work((cell, 16))
            finally:
                run._DEC = dec
    k = len(replies) // 3
    return [
        [idx, condition, j, replies[j], replies[j + k], replies[j + 2 * k]]
        for j in range(k)
    ]


conditions = ["clean", "p3", "p4", "p6", "p8", "w192"]
if __name__ == "__main__":
    root = Path(sys.argv[1])
    lines = (root / "urls.txt").read_text().splitlines()
    assert lines[:6:2] == list(run.PAYLOADS.values()) and len(lines) == 24
    jobs = [(root, i, s, m) for i, s in enumerate(lines) for m in conditions]
    with Pool(4, initializer=init) as pool, open("reads.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("id condition sample I M N".split())
        for rows in pool.imap(compare, jobs):
            w.writerows(rows)
            f.flush()
