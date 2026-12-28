"""Exploratory ceilings only. Raw alternatives may fail structural or library checks."""

import csv
from pathlib import Path

root = Path(__file__).resolve().parent


def read(f):
    with (root / f).open() as src:
        return list(csv.DictReader(src))


choices = read("choices.csv")
metrics = {(r["id"], r["mask"]): r for r in read("scores.csv")}
with (root / "ceilings.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("sdk condition n current eligible any_positive_margin any_mask".split())
    for sdk in ("mlkit", "vision"):
        reads = {r["file"]: r["status"] == "1" for r in read(sdk + ".csv")}
        for t in ("clean", "blur"):
            trials = []
            for r in choices:
                if r["group"] != "long":
                    continue
                i = r["id"]
                hits = [m for m in "01234567" if reads[f"{i}-{m}-{t}.png"]]
                trials.append(
                    [
                        r["current"] in hits,
                        any(m in r["eligible"] for m in hits),
                        any(int(metrics[i, m]["worst"]) > 0 for m in hits),
                        bool(hits),
                    ]
                )
            w.writerow([sdk, t, len(trials), *map(sum, zip(*trials))])
