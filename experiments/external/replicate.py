"""Run OpenQR's published main experiment without modifying upstream data."""

import csv, os
from multiprocessing import Pool
from pathlib import Path
import cv2, run
import pyarrow.parquet as pq

if __name__ == "__main__":
    cv2.setNumThreads(1)
    rows = pq.read_table(Path(run.DATA) / "results.parquet").to_pylist()
    expected = {(r["cid"], r["sample"], r["decoder"]): int(r["success"]) for r in rows}
    assert len(expected) == len(rows) == 58048
    cells = run.gen_cells()
    with Pool(5, initializer=run._init) as pool, open("replication.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "cell experiment ppm reader original replay gains losses mismatch_samples".split()
        )
        for cell, tests in zip(cells, pool.imap(run.work, [(c, 16) for c in cells])):
            for name in ("zbar", "opencv", "wechat", "zxing"):
                old = []
                new = []
                for row in tests:
                    if row[14] == name:
                        old.append(expected.pop((row[0], row[13], name)))
                        new.append(row[15])
                assert len(old) == 16
                delta = [b - a for a, b in zip(old, new)]
                w.writerow(
                    [
                        cell["cid"],
                        cell["exp"],
                        cell["ppm"],
                        name,
                        sum(old),
                        sum(new),
                        delta.count(1),
                        delta.count(-1),
                        " ".join(str(j) for j, t in enumerate(delta) if t),
                    ]
                )
    assert not expected
