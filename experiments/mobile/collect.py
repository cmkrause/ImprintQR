"""Combine downloaded Actions outputs. Pass a folder containing mlkit-0.csv etc."""

import csv, sys
from pathlib import Path

root = Path(__file__).resolve().parent
folder = Path(sys.argv[1])

for sdk in ("mlkit", "vision"):
    records = {}
    for shard in range(5):
        part = list(csv.DictReader((folder / f"{sdk}-{shard}.csv").open()))
        assert len(part) == [3000, 3145, 3144, 3072, 236][shard]
        for r in part:
            key = r["file"]
            assert key not in records and r["status"] in ("1", "0", "X")
            assert shard == 4 or int(key.split("-")[0]) % 4 == shard
            records[key] = r["status"]
    with (root / f"{sdk}.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["file", "status"])
        for k in sorted(records, key=lambda name: (int(name.split("-")[0]), name)):
            w.writerow([k, records[k]])
