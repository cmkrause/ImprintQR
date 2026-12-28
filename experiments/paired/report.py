"""Paired inference. Treat each synthetic payload, not each scan, as a unit."""

from pathlib import Path
from collections import Counter
import csv
import numpy as np
from scipy import stats
from run import readers, case

root = Path(__file__).resolve().parent
rows = list(csv.DictReader((root / "reads.csv").open()))
assert len(rows) == 1000
for i, r in enumerate(rows):
    family, data, label, style, colors = case(i)
    assert (int(r["id"]), r["family"], r["label"], r["style"], r["colors"]) == (
        i,
        family,
        label,
        style,
        "/".join(colors),
    )
    assert int(r["imver"]) and int(r["spare"]) >= 1
extra = list(csv.DictReader((root / "plain.csv").open()))
assert len(extra) == len(rows)
for r, e in zip(rows, extra):
    assert r["id"] == e["id"]
    r["P"] = e["P"]
arms = "INMP"
raw = np.array([[list(row[k]) for k in arms] for row in rows]).reshape(
    1000, len(arms), 5, 12
)
assert set(np.unique(raw)) <= set("01XE")
ok = raw == "1"
out = []


def compare(label, x, control=1, binary=False):
    vals = x.reshape(len(x), len(arms), -1).mean(axis=2)
    a, b = vals[:, 0], vals[:, control]
    d = a - b
    se = stats.sem(d)
    lo, hi = d.mean() + np.array([-1, 1]) * stats.t.ppf(0.975, len(d) - 1) * se
    win, loss = int(sum(d > 0)), int(sum(d < 0))
    if binary:
        p = stats.binomtest(win, win + loss).pvalue if win + loss else 1
    else:
        p = stats.ttest_rel(a, b).pvalue if se else 1
    out.append(
        [
            label,
            arms[control],
            len(d),
            *[round(100 * z, 5) for z in [a.mean(), b.mean(), d.mean(), lo, hi]],
            win,
            loss,
            format(p, ".6g"),
        ]
    )


for c in [1, 2, 3]:
    compare("clean", ok[:, :, 0], c)
    compare("stress", ok[:, :, 1:], c)
    compare("unanimous", ok[:, :, 0].all(axis=-1), c, True)
    for j, key in enumerate(["resize", "blur", "perspective", "jpeg"], 1):
        compare(key, ok[:, :, j], c)
    for field in ["family", "style", "label"]:
        for k in sorted(set(r[field] for r in rows)):
            ids = [r[field] == k for r in rows]
            compare(field + ":" + k, ok[ids, :, 0], c)
            compare("stress:" + field + ":" + k, ok[ids, :, 1:], c)
    ids = [r["family"] != "unicode" for r in rows]
    compare("ASCII", ok[ids, :, 0], c)
    compare("stress:ASCII", ok[ids, :, 1:], c)
    ids = [r["family"] in ("short", "attendance", "long") for r in rows]
    compare("URLs", ok[ids, :, 0], c)
    compare("stress:URLs", ok[ids, :, 1:], c)
    for j, key in enumerate(readers):
        compare("reader:" + key, ok[:, :, 0, j], c, True)
        compare("stress:reader:" + key, ok[:, :, 1:, j], c)
    for split, ids in [
        ("one", ["|" not in r["label"] for r in rows]),
        ("two", ["|" in r["label"] for r in rows]),
    ]:
        compare("lines:" + split, ok[ids, :, 0], c)
        compare("stress:lines:" + split, ok[ids, :, 1:], c)
    compare("stress:omit-both-opencv", np.delete(ok[:, :, 1:], [2, 3], axis=3), c)
    compare("clean:omit-both-opencv", np.delete(ok[:, :, 0], [2, 3], axis=2), c)
    for j in range(12):
        compare("omit:" + readers[j], np.delete(ok[:, :, 0], j, axis=2), c)
with (root / "contrasts.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "endpoint control pairs imprint_pct control_pct gap_pp low_pp high_pp better worse p_two_sided".split()
    )
    w.writerows(out)
with (root / "counts.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("arm condition reader exact no_read nonmatch error".split())
    for c, arm in enumerate(arms):
        for j, cond in enumerate(["clean", "resize", "blur", "perspective", "jpeg"]):
            for k, name in enumerate(readers):
                q = Counter(raw[:, c, j, k])
                w.writerow([arm, cond, name, *[q[s] for s in "10XE"]])
        print(arm, Counter(raw[:, c, 0].flat), Counter(raw[:, c, 1:].flat))
for x in out:
    if x[0] in ("clean", "stress", "unanimous"):
        print(*x)
print(
    "median versions",
    [np.median([int(r[k]) for r in rows]) for k in ["imver", "normalver"]],
)

with (root / "discordance.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "control",
            "condition",
            "both_exact",
            "imprint_only",
            "control_only",
            "neither",
        ]
    )
    for c in [1, 2, 3]:
        for key, view in [("clean", ok[:, :, 0]), ("stress", ok[:, :, 1:])]:
            counts = Counter(zip(view[:, 0].flat, view[:, c].flat))
            w.writerow(
                [
                    arms[c],
                    key,
                    *[counts[a, b] for a, b in [(1, 1), (1, 0), (0, 1), (0, 0)]],
                ]
            )
with (root / "destinations.csv").open("w", encoding="utf8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "destination"])
    for i in range(len(rows)):
        w.writerow([i, case(i)[1]])
