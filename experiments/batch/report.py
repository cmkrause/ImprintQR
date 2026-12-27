from pathlib import Path
from statistics import median
import csv

keys = []
for runtime in ("python", "browser"):
    with Path(__file__).with_name(runtime + ".csv").open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r["id"]) for r in rows] == list(range(200))
    keys.append([(r["version"], r["ec"], r["mask"]) for r in rows])
    for sample in (rows, rows[::2], rows[1::2]):
        values = [float(r["generate_ms"]) + float(r["png_ms"]) for r in sample]
        print(
            runtime,
            len(sample),
            round(sum(values) / 1000, 2),
            round(median(values), 1),
            round(sorted(values)[len(values) * 95 // 100 - 1], 1),
        )
print("identical selections", sum(a == b for a, b in zip(*keys)))
