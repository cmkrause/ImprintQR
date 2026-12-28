"""Exact paired tests on the separately collected clean platform results."""

import csv
from pathlib import Path
from scipy.stats import binomtest

root = Path(__file__).resolve().parent
with (root / "platforms.csv").open("w") as out:
    w = csv.writer(out, lineterminator="\n")
    w.writerow(
        "platform control both imprint_only control_only neither gap_pp p_two_sided".split()
    )
    for name in ["mlkit", "vision"]:
        with (root / (name + ".csv")).open() as f:
            rows = list(csv.DictReader(f))
        status = {r["file"]: r["status"] for r in rows}
        assert len(status) == len(rows) == 3000
        assert set(status.values()) <= set("10X"), "Check platform errors first"
        for arm in "NM":
            pairs = [
                (status[f"{i}-I.png"] == "1", status[f"{i}-{arm}.png"] == "1")
                for i in range(1000)
            ]
            a, b, c, d = [
                pairs.count(t)
                for t in [(True, True), (True, False), (False, True), (False, False)]
            ]
            p = binomtest(b, b + c).pvalue if b + c else 1
            w.writerow([name, arm, a, b, c, d, (b - c) / 10, format(p, ".8g")])
