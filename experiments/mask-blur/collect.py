"""Pass the directory containing mlkit-0.csv through vision-1.csv."""

import sys, csv
from study import root, sample_ids
from pathlib import Path

folder = Path(sys.argv[1])
for sdk in ["mlkit", "vision"]:
    seen = {}
    for j in range(2):
        tags = [f"{m}-{t}" for m in range(8) for t in ["clean", "blur"]] + [
            "I-192",
            "I-240",
            "N-144",
            "N-192",
            "M-144",
            "M-192",
        ]
        expected = [
            f"{i}-{tag}.png" for i, g in list(sample_ids())[j::2] for tag in tags
        ]
        rows = list(csv.DictReader((folder / f"{sdk}-{j}.csv").open()))
        assert [r["file"] for r in rows] == expected
        for r in rows:
            assert r["status"] in ("1", "0", "X")
            seen[r["file"]] = r["status"]
    assert len(seen) == 6688
    with (root / f"{sdk}.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["file", "status"])
        w.writerows(sorted(seen.items()))
