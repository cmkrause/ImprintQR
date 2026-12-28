"""Read archived platform observations. Each destination contributes one paired difference."""

from pathlib import Path
import csv
import numpy as np
from scipy import stats

root = Path(__file__).resolve().parent
conditions = {8: "resize", 9: "blur", 10: "perspective", 15: "jpeg"}
fields = "sdk control condition n imprint plain delta_pp lower upper wins losses p holm_p".split()
out = []


def compare(sdk, control, condition, x, y):
    d = x - y
    z = stats.t.ppf(0.975, len(d) - 1) * stats.sem(d)
    a, b = int(sum(d > 0)), int(sum(d < 0))
    if condition == "overall":
        p = stats.ttest_rel(x, y).pvalue if np.std(d) else float(not d.mean())
    else:
        p = stats.binomtest(a, a + b).pvalue if a + b else 1
    out.append(
        [
            sdk,
            control,
            condition,
            len(d),
            100 * x.mean(),
            100 * y.mean(),
            100 * d.mean(),
            100 * (d.mean() - z),
            100 * (d.mean() + z),
            a,
            b,
            p,
            None,
        ]
    )


for sdk in ("mlkit", "vision"):
    rows = list(csv.DictReader((root / f"{sdk}.csv").open()))
    reads = {r["file"]: r["status"] for r in rows}
    assert len(rows) == len(reads) == 12597 and set(reads.values()) <= set("10X")
    scores = np.array(
        [
            [[reads[f"{i}-{a}-{j}.png"] for j in conditions] for a in "INM"]
            for i in range(1000)
        ]
    )
    print(sdk, [(a, int((scores[:, k] == "X").sum())) for k, a in enumerate("INM")])
    ok = (scores == "1").astype(float)
    for k, control in enumerate("NM", 1):
        compare(sdk, control, "overall", ok[:, 0].mean(1), ok[:, k].mean(1))
        for j, condition in enumerate(conditions.values()):
            compare(sdk, control, condition, ok[:, 0, j], ok[:, k, j])
tests = sorted((r for r in out if r[2] == "overall"), key=lambda r: r[-2])
last = 0
for i, r in enumerate(tests):
    last = r[-1] = min(1, max(last, (len(tests) - i) * r[-2]))
with (root / "contrasts.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(fields)
    for r in out:
        w.writerow([format(v, ".9g") if isinstance(v, float) else v for v in r])

with (root / "sign.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["sdk", "control", "wins", "losses", "p", "holm_p"])
    last = 0
    sign = []
    for r in tests:
        a, b = r[9:11]
        sign.append((stats.binomtest(a, a + b).pvalue if a + b else 1, r))
    for i, (p, r) in enumerate(sorted(sign)):
        last = min(1, max(last, (len(sign) - i) * p))
        w.writerow([*r[:2], *r[9:11], p, last])
