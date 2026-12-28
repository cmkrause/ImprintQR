"""Choose the rule on development only, then assess the fixed choice."""

from pathlib import Path
import sys, csv
from collections import defaultdict
from scipy import stats
import numpy as np

root = Path(__file__).resolve().parent
sdks = ["mlkit", "vision"]
rules = ["penalty", "edges", "blend", "misses"]


def load(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


def save(name, fields, rows):
    with (root / name).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields.split())
        w.writerows(rows)


cases = {r["id"]: r for r in load("cases.csv")}
assert len(cases) == 304
scores = defaultdict(list)
for r in load("scores.csv"):
    assert r["current"] == cases[r["id"]]["mask"]
    if r["eligible"] == "1":
        scores[r["id"]].append(r)
assert set(cases) == set(scores)
choices = {}
for i, rows in scores.items():
    m = cases[i]["mask"]
    assert any(r["mask"] == m for r in rows)
    choices[i] = {"current": m}
    for rule in rules:
        choices[i][rule] = min(
            rows,
            key=lambda r: (
                int(r[rule]),
                r["mask"] != m,
                -int(r["spare"]),
                int(r["words"]),
                int(r["mask"]),
            ),
        )["mask"]
save(
    "choices.csv",
    "id group current eligible penalty edges blend misses",
    [
        [
            i,
            cases[i]["group"],
            c["current"],
            "".join(sorted(r["mask"] for r in scores[i])),
            *[c[k] for k in rules],
        ]
        for i, c in choices.items()
    ],
)
reads = {}
for sdk in sdks:
    records = load(sdk + ".csv")
    reads[sdk] = {r["file"]: r["status"] for r in records}
    assert len(reads[sdk]) == len(records) == 6688 and set(reads[sdk].values()) <= set(
        "10X"
    )


def ids(group):
    return [i for i, r in cases.items() if r["group"] == group]


def observed(sdk, i, tag):
    return int(reads[sdk][f"{i}-{tag}.png"] == "1")


def get(sdk, i, rule, condition):
    if rule == "best":
        return max(observed(sdk, i, r["mask"] + "-" + condition) for r in scores[i])
    if rule not in choices[i]:
        return observed(sdk, i, rule)
    return observed(sdk, i, choices[i][rule] + "-" + condition)


def pairs(group, sdk, rule, condition):
    a, b = np.array(
        [
            (get(sdk, i, rule, condition), get(sdk, i, "current", condition))
            for i in ids(group)
        ]
    ).T
    d = a - b
    win = int(sum(d > 0))
    loss = int(sum(d < 0))
    return a, b, d, win, loss


def objective(rule):
    losses = sum(pairs("development", sdk, rule, "clean")[4] for sdk in sdks)
    gain = sum(pairs("development", sdk, rule, "blur")[2].sum() for sdk in sdks)
    return losses, -gain, rules.index(rule)


choice = min(rules, key=objective)
print("Selected", choice)


def report(groups):
    rows = []
    for group in groups:
        for sdk in sdks:
            for rule in rules + [
                "best",
                "I-192",
                "I-240",
                "M-144",
                "M-192",
                "N-144",
                "N-192",
            ]:
                for condition in (
                    ["clean", "blur"] if rule in rules + ["best"] else ["blur"]
                ):
                    a, b, d, w, l = pairs(group, sdk, rule, condition)
                    p = stats.binomtest(w, w + l).pvalue if w + l else 1
                    hw = stats.t.ppf(0.975, len(d) - 1) * stats.sem(d)
                    lo, hi = (
                        (100 * (d.mean() - hw), 100 * (d.mean() + hw))
                        if np.std(d)
                        else ("", "")
                    )
                    rows.append(
                        [
                            group,
                            sdk,
                            condition,
                            rule,
                            len(a),
                            b.sum(),
                            a.sum(),
                            w,
                            l,
                            100 * d.mean(),
                            lo,
                            hi,
                            p,
                            None,
                        ]
                    )
    return rows


fields = (
    "group sdk condition rule n baseline exact gains losses delta_pp low high p holm"
)
dev = report(["development"])
save("development.csv", fields, dev)
if "--development" in sys.argv:
    sys.exit()
results = report(["long", "attendance", "diagnostic"])
tests = sorted(
    [
        r
        for r in results
        if r[0] == "long" and r[2] == "blur" and r[3] in (choice, "I-192")
    ],
    key=lambda r: r[-2],
)
assert len(tests) == 4
prev = 0
for j, r in enumerate(tests):
    prev = r[-1] = max(prev, min(1, (4 - j) * r[-2]))
    print(r)
save("comparisons.csv", fields, results)
for sdk in sdks:
    print(sdk, "nonmatches", sum(v == "X" for v in reads[sdk].values()))
