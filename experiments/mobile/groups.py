"""Descriptive subgroup results, kept apart from planned contrasts."""

import csv
from pathlib import Path

root = Path(__file__).resolve().parent
designs = list(csv.DictReader((root.parent / "paired/reads.csv").open()))
with (root / "groups.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["sdk", "group", "images", "I", "N", "M", "I_blur", "N_blur", "M_blur"])
    for sdk in ("mlkit", "vision"):
        if not (root / f"{sdk}.csv").exists():
            continue
        statuses = {
            r["file"]: r["status"] == "1"
            for r in csv.DictReader((root / f"{sdk}.csv").open())
        }
        groups = {}
        for r in designs:
            for group in [
                r["family"],
                r["style"],
                "two" if "|" in r["label"] else "one",
                "urls" if r["family"] in ("short", "long", "attendance") else "other",
            ]:
                groups.setdefault(group, []).append(r["id"])
        for group, ids in sorted(groups.items()):

            def percent(indices, a):
                return round(
                    100
                    * sum(statuses[f"{i}-{a}-{j}.png"] for i in ids for j in indices)
                    / (len(ids) * len(indices)),
                    3,
                )

            w.writerow(
                [
                    sdk,
                    group,
                    len(ids),
                    *[percent(js, a) for js in ((8, 9, 10, 15), (9,)) for a in "INM"],
                ]
            )
