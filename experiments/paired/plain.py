"""Post hoc sensitivity comparison: same public API, omit imprint."""

import csv, os
from concurrent.futures import ProcessPoolExecutor
from run import root, case, frames, readers, imprintqr, core


def run(i):
    import panel
    from extra import check

    d = case(i)[1]
    qr = imprintqr.generate(d)
    src = core._render(qr.matrix, 8)
    reads = "".join(panel.read(im, d) + check(im, d) for im in frames(src, i))
    assert len(reads) == 60
    return i, qr.version, qr.error_correction, qr.mask, reads


if __name__ == "__main__":
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", "7"))) as pool, (
        root / "plain.csv"
    ).open("w", buffering=1) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "version", "ec", "mask", "P"])
        w.writerows(pool.map(run, range(1000)))
