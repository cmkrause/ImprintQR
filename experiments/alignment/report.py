"""Combine preexisting observations with the isolated interventions."""

from pathlib import Path
import csv
from collections import Counter
from scipy.stats import binomtest

root = Path(__file__).resolve().parent


def load(p):
    with (root / p).open() as f:
        return list(csv.DictReader(f))


def save(name, fields, rows):
    with (root / name).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields.split())
        w.writerows(rows)


cases = [r for r in load("../density/cases.csv") if int(r["version"]) >= 7]
assert len(cases) == 204
out = []
summary = []
steps = []
levels = {"native": "", "moderate": "300r83", "strong": "400r120"}
for sdk in ("mlkit", "vision"):
    new = load(sdk + ".csv")
    d = {r["file"]: r["status"] for r in new}
    old = {r["file"]: r["status"] for r in load("../density/" + sdk + ".csv")}
    assert len(d) == len(new) == 1723 and set(d.values()) <= set("01X")
    print(sdk, Counter(d.values()))
    for level, tag in levels.items():
        group = {}
        for r in cases:
            k = r["key"]

            def get(arm):
                if level == "native" or arm in ("restored", "alone"):
                    return d[f"{k}-{arm}-{level}.png"]
                return old[k + "-" + ("p" if arm == "full" else "m") + tag + ".png"]

            values = [get(a) for a in ("full", "restored", "alone", "plain")]
            out.append([sdk, k, r["group"], level, *values])
            g = r["group"]
            for label in (
                [g, g + "-v" + r["version"]]
                if g == "long"
                else [g + "-v" + r["version"] if g == "fixed" else g]
            ):
                group.setdefault(label, []).append([int(s == "1") for s in values])
        for label, arr in group.items():
            gain = sum(b > a for a, b, c, d1 in arr)
            loss = sum(b < a for a, b, c, d1 in arr)
            p = binomtest(gain, gain + loss).pvalue if gain + loss else 1
            summary.append(
                [
                    sdk,
                    level,
                    label,
                    len(arr),
                    *map(sum, zip(*arr)),
                    gain,
                    loss,
                    p if label == "long" else "",
                ]
            )
    for r in cases:
        k = r["key"]
        if k + "-rotate90.png" in d:
            steps.append(
                [
                    sdk,
                    k,
                    *[
                        d[k + "-" + t + ".png"]
                        for t in (
                            "full-native",
                            "rotate90",
                            "rotate180",
                            "rotate270",
                            "pad1",
                            "pad2",
                            "pad3",
                            "pad4",
                        )
                    ],
                ]
            )
save("pairs.csv", "sdk key group condition full restored alone plain", out)
save(
    "totals.csv",
    "sdk condition group n full restored alone plain gains losses p",
    summary,
)
save("orientation.csv", "sdk key original r90 r180 r270 pad1 pad2 pad3 pad4", steps)
for file, a, b, n in [
    ("legacy", "original", "variant", 9728),
    ("model2", "archived", "model2", 9728),
    ("single-bit", "original", "variant", 209),
    ("micro", "broad", "model2", 3600),
]:
    data = load(file + ".csv")
    assert len(data) == n
    print(file, Counter((r[a], r[b]) for r in data))
