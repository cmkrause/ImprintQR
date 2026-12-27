"""Paired sensitivity analysis for the fewest damaged codewords rule."""

import csv
from pathlib import Path
import numpy as np

root = Path(__file__).parent


def read(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


rows = read("masks.csv")
for r, d in zip(rows, read("damage.csv"), strict=True):
    assert (r["id"], r["mask"]) == (d["id"], d["mask"])
    r.update(d)
print("function overlap designs", len({r["id"] for r in rows if int(r["function"])}))
print(
    "varying function flips",
    sum(
        len({r["function"] for r in rows[i : i + 8]}) > 1
        for i in range(0, len(rows), 8)
    ),
)
for own, other in [("zx", "jsqr"), ("jsqr", "zx")]:
    gains = []
    for i in range(0, len(rows), 8):
        valid = [r for r in rows[i : i + 8] if r[own][0] == "1"]
        pick = min(valid, key=lambda r: int(r["words"]))
        gains.append(pick[other][1:].count("1") - valid[0][other][1:].count("1"))
    g = np.array(gains)
    print(
        own,
        "wins/losses",
        sum(g > 0),
        sum(g < 0),
        "case 78",
        g[78],
        "by payload",
        g.reshape(-1, 6).sum(0),
    )
    print(
        "95% paired pp",
        np.percentile(
            np.random.default_rng(432)
            .choice(g.reshape(36, 6).mean(1), (10000, 36))
            .mean(1)
            * 100
            / 16,
            [2.5, 97.5],
        ),
    )
