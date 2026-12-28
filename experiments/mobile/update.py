"""Describe revised outputs separately from frozen paired inference."""

from pathlib import Path
import csv
from collections import Counter

root = Path(__file__).resolve().parent


def load(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


prior = load("../paired/reads.csv")
parity = load("parity.csv")
assert len(parity) == 1000 and all(
    int(r["id"]) == i and r["same"] == "1" for i, r in enumerate(parity)
)
changed = {int(r["id"]) for r in load("changed.csv")}
different = {
    i
    for i, (p, q) in enumerate(zip(prior, parity))
    if (p["imver"], p["ec"], p["mask"]) != (q["py_v"], q["py_ec"], q["py_mask"])
}
assert changed == different | {245}
ids = [str(i) for i in sorted(changed)]
for platform in ("mlkit", "vision"):
    if not (root / f"{platform}.csv").exists():
        continue
    clean = {r["file"]: r["status"] for r in load(f"../paired/{platform}.csv")}
    stress = {r["file"]: r["status"] for r in load(f"{platform}.csv")}
    for group, conditions in [("clean", ["clean"]), ("stress", [8, 9, 10, 15])]:

        def baseline(i, j):
            return clean[f"{i}-I.png"] if j == "clean" else stress[f"{i}-I-{j}.png"]

        for stage in ("baseline", "revised"):
            scores = Counter(
                (
                    stress[f"{i}-after-{j}.png"]
                    if stage == "revised" and i in changed
                    else baseline(i, j)
                )
                for i in range(1000)
                for j in conditions
            )
            print(platform, group, stage, scores)
        for i in sorted(changed):
            for j in conditions:
                if i != 245 and baseline(i, j) != stress[f"{i}-before-{j}.png"]:
                    print("Repeat changed", i, j)
