import csv
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent


def rows(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


probe = rows("probe.csv")
readers = list(probe[0])[6:]
assert len(readers) == 12
panel = rows("../compatibility/panel.csv")
quirc = rows("../compatibility/quirc.csv")
assert len(panel) == len(quirc) == 216
unicode_ids = set(range(4, 72, 6))


def stats(group):
    assert len(group) == 12
    return [
        sum(r[k][s].count(v) for r in group for k in readers)
        for s in [slice(3), slice(3, None)]
        for v in "1X"
    ]


for mode, kind in [("resilient", "ink"), ("plain", "plain")]:
    old = [
        r | q
        for r, q in zip(panel, quirc)
        if r["mode"] == mode and int(r["id"]) in unicode_ids
    ]
    same = [r for r in probe if r["eci"] == "1" and r["kind"] == kind]
    ranked = {r["id"]: r for r in probe if r["kind"] == "ranked"}
    best = [ranked.get(r["id"], r) for r in same] if kind == "ink" else same
    print(
        mode, stats(old), stats(same), stats(best), min(int(r["margin"]) for r in best)
    )
    for k in readers:
        print(
            k, *[sum(r[k][3:].count("1") for r in group) for group in [old, same, best]]
        )
print(
    "trace",
    Counter((r["reader"], r["replay"], r["forcedUTF8"]) for r in rows("trace.csv")),
)
control = rows("control.csv")
print(
    "historical",
    Counter(
        r["adjusted"] for r in control if r["mode"] in ["resilient", "fast", "plain"]
    ),
)
print(
    "masks",
    Counter(
        (r["original"], r["adjusted"])
        for r in control
        if r["mode"] not in ["resilient", "fast", "plain"]
    ),
)
ink = [r for r in probe if r["eci"] == "1" and r["kind"] == "ink"]
safe = [ranked[r["id"]] if int(r["margin"]) < 1 else r for r in ink]
assert min(int(r["margin"]) for r in safe) >= 1
assert len(control) == 185 and len(rows("trace.csv")) == 775
print("repair reserve only", stats(safe))
print(
    "excluding nuintun",
    sum(r[k][3:].count("1") for r in safe for k in readers if k != "nuintun"),
)
