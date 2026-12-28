"""Summaries of timing, reader transfer and density. No rule fitting here."""

from study import root
import csv
import numpy as np
from collections import Counter


def load(path):
    with (root / path).open() as f:
        return list(csv.DictReader(f))


raw = load("readers.csv")
panel = {r["file"]: r["reads"] for r in raw}
assert len(raw) == len(panel) == 6688 and all(len(v) == 12 for v in panel.values())
choices = load("choices.csv")
cases = {r["id"]: r for r in load("cases.csv")}
chosen = [
    r["rule"] for r in load("comparisons.csv") if r["holm"] and r["rule"] != "I-192"
][0]
mobile = {
    k: {r["file"]: r["status"] for r in load(k + ".csv")} for k in ("mlkit", "vision")
}


def sample(row, mode):
    key = row[mode] if mode in row else mode
    return row["id"] + "-" + key


def exact(files):
    return sum(panel[k].count("1") for k in files)


with (root / "panel-summary.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("group rule images changes clean_exact blur_exact pairs".split())
    for group in ["diagnostic", "development", "long", "attendance"]:
        selected = [r for r in choices if r["group"] == group]
        for rule in [
            "current",
            chosen,
            "I-192",
            "I-240",
            "N-144",
            "N-192",
            "M-144",
            "M-192",
        ]:
            if rule in selected[0]:
                changes = sum(r[rule] != r["current"] for r in selected)
                clean = exact([sample(r, rule) + "-clean.png" for r in selected])
                suffix = "-blur.png"
            else:
                changes = clean = ""
                suffix = ".png"
            w.writerow(
                [
                    group,
                    rule,
                    len(selected),
                    changes,
                    clean,
                    exact([sample(r, rule) + suffix for r in selected]),
                    len(selected) * 12,
                ]
            )
with (root / "density.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("sdk version n pitch144 baseline chosen wide192 wide240".split())
    for sdk, reads in mobile.items():
        for v in sorted(
            set(int(c["version"]) for c in cases.values() if c["group"] == "long")
        ):
            selected = [
                r
                for r in choices
                if r["group"] == "long" and int(cases[r["id"]]["version"]) == v
            ]
            w.writerow(
                [
                    sdk,
                    v,
                    len(selected),
                    round(144 / (25 + 4 * v), 2),
                    *[
                        sum(reads[sample(r, k) + suffix] == "1" for r in selected)
                        for k, suffix in [
                            ("current", "-blur.png"),
                            (chosen, "-blur.png"),
                            ("I-192", ".png"),
                            ("I-240", ".png"),
                        ]
                    ],
                ]
            )
for group in ["development", "long", "attendance", "diagnostic"]:
    print(group, Counter(len(r["eligible"]) for r in choices if r["group"] == group))
for row in choices:
    if row["group"] == "diagnostic":
        print(
            row["id"],
            "original",
            row["current"],
            "selected",
            row[chosen],
            "viable",
            [
                m
                for m in row["eligible"]
                if all(
                    reads[sample(row, m) + "-clean.png"] == "1"
                    for reads in mobile.values()
                )
            ],
        )
