"""Analyze one destination at a time within each version and SDK."""

import csv
from pathlib import Path
import numpy as np
from scipy import stats

root = Path(__file__).resolve().parent


def load(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


def save(name, fields, records):
    with (root / name).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields.split())
        for r in records:
            w.writerow([format(x, ".10g") if isinstance(x, float) else x for x in r])


cases = load("cases.csv")
groups = {
    "long": [],
    "attendance": [],
    **{f"v{v}": [] for v in range(6, 11)},
    "diagnostic": [],
}
for row in cases:
    groups["v" + row["version"] if row["group"] == "fixed" else row["group"]].append(
        row["key"]
    )
assert [len(g) for g in groups.values()] == [100, 50, 20, 20, 20, 20, 20, 6]
panel = {r["file"]: r["reads"] for r in load("panel.csv")}
tags = list(dict.fromkeys(k.split("-")[1][:-4] for k in panel))
assert len(panel) == 9728 and len(tags) == 38
assert all(len(r) == 12 and set(r) <= set("01XE") for r in panel.values())


def encoded(group, tag):
    return [f"{key}-{tag}.png" for key in groups[group]]


def summary():
    for group in groups:
        for tag in tags:
            blocks = [panel[k] for k in encoded(group, tag)]
            yield [
                group,
                tag,
                len(blocks),
                sum(x.count("1") for x in blocks),
                *(s.count("1") for s in zip(*blocks)),
            ]


save(
    "panel-counts.csv",
    "group tag n total cpp zbar opencv aruco wechat java jsqr zxingjs nuintun qr reader quirc",
    summary(),
)

rates = []
comparisons = []
screens = []
tests = [("p300r83", "p250r83"), ("p400r120", "p300r120"), ("p300r83", "w144")]
for sdk in ("mlkit", "vision"):
    data = load(sdk + ".csv")
    d = {r["file"]: r["status"] for r in data}
    assert (
        len(data) == len(d) == 9728
        and d.keys() == panel.keys()
        and set(d.values()) <= set("01X")
    )
    print(sdk, "nonmatches", sum(v == "X" for v in d.values()))
    for group, keys in groups.items():
        hits = {
            t: np.array([int(d[k] == "1") for k in encoded(group, t)]) for t in tags
        }
        n = len(keys)
        for t, x in hits.items():
            k = int(x.sum())
            lo, hi = stats.binomtest(k, n).proportion_ci(method="wilson")
            rates.append([sdk, group, t, n, k, 100 * k / n, 100 * lo, 100 * hi])
        for p in (300, 400):
            for r in (83, 120):
                x = hits[f"p{p}r{r}"]
                y = hits[f"a{p}r{r}"]
                screens.append(
                    [
                        sdk,
                        group,
                        p / 100,
                        r / 100,
                        n,
                        x.sum(),
                        y.sum(),
                        sum(x * y),
                        sum(x != y),
                    ]
                )
        if group == "long":
            for new, old in tests:
                delta = hits[new] - hits[old]
                a, b = int(sum(delta > 0)), int(sum(delta < 0))
                p = stats.binomtest(a, a + b).pvalue if a + b else 1.0
                mean = 100 * delta.mean()
                half = 100 * stats.t.ppf(0.975, n - 1) * stats.sem(delta)
                comparisons.append(
                    [
                        sdk,
                        new,
                        old,
                        n,
                        a,
                        b,
                        mean,
                        mean - half if half else None,
                        mean + half if half else None,
                        p,
                        None,
                    ]
                )
prev = 0
for i, row in enumerate(sorted(comparisons, key=lambda x: x[-2])):
    row[-1] = prev = max(prev, min(1, (len(comparisons) - i) * row[-2]))
save("rates.csv", "sdk group tag n exact pct wilson_low wilson_high", rates)
save(
    "comparisons.csv",
    "sdk new baseline n gains losses delta_pp low high p holm",
    comparisons,
)
save(
    "registration.csv",
    "sdk group pitch radius n original alternate both changed",
    screens,
)
