"""Supplemental Studio-reader results from the deterministic OpenQR capture stream."""

import csv, sys, subprocess, tempfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import compare as bench
from types import SimpleNamespace


def studio(task):
    root, i, url = task
    bench.cv2.setNumThreads(1)
    with tempfile.TemporaryDirectory() as folder:
        counter = 0

        def emit(frame, expect):
            nonlocal counter
            assert bench.cv2.imwrite(f"{folder}/{counter}.png", frame)
            counter += 1
            return []

        bench.run._DEC = SimpleNamespace(all=emit)
        for condition in bench.conditions:
            bench.compare((root, i, url, condition))
        assert counter == 243
        opt = (
            subprocess.check_output(
                ["node", str(Path(__file__).with_name("studio.cjs")), folder],
                input=url.encode(),
            )
            .decode()
            .strip()
        )
        assert len(opt) == counter
        rows = []
        for m in bench.conditions:
            k = 1 if m == "clean" else 16
            rows.extend(
                [[i, m, j, opt[j], opt[j + k], opt[j + 2 * k]] for j in range(k)]
            )
            opt = opt[3 * k :]
        return rows


if __name__ == "__main__":
    root = Path(sys.argv[1])
    lines = (root / "urls.txt").read_text().splitlines()
    with ProcessPoolExecutor(4) as pool, open("studio.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("id condition sample I M N".split())
        for rows in pool.map(studio, [(root, i, s) for i, s in enumerate(lines)]):
            w.writerows(rows)
            f.flush()
