"""Summarize paired results. No QR generation required to replay the CSV."""

import csv, json, sys
import numpy as np
from pathlib import Path

root = Path(__file__).parent
cache = Path("build/3e")
cases = [json.loads(s) for s in (root / "development.jsonl").read_text().splitlines()]
assert [c["id"] for c in cases] == list(range(216))
if "--collect" in sys.argv:
    rows = []
    for i in range(len(cases)):
        winners = [json.loads((cache / f"{a}{i}.json").read_text()) for a in ("py", "js")]
        for row in json.loads((cache / f"case{i}.json").read_text()):
            rows.append(
                row + [a["winner"] if row[1:3] == [a["v"], a["ec"]] else "" for a in winners]
            )
    with (root / "masks.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("id version ec mask penalty zx jsqr pythonWinner jsWinner".split())
        w.writerows(rows)
with (root / "masks.csv").open() as f:
    rows = list(csv.DictReader(f))
print(len(rows), "masks, wrong reads", sum(r[k].count("X") for r in rows for k in ("zx", "jsqr")))


def evaluate(i, engine):
    own, other = ("zx", "jsqr") if engine == "python" else ("jsqr", "zx")
    key = engine + "Winner"
    level = [r for r in rows if int(r["id"]) == i and r[key] != ""]
    assert [int(r["mask"]) for r in level] == list(range(8))
    valid = [r for r in level if r[own][0] == "1"]
    scores = np.array(
        [[[b == "1" for b in r[k]] for k in (other, own)] for r in valid], dtype=float
    )
    res = next(j for j, r in enumerate(valid) if r[key] == r["mask"])
    cost = min(range(len(valid)), key=lambda j: int(valid[j]["penalty"]))
    best = scores[:, 0, 1:].sum(1).argmax()
    both = scores[:, :, 1:].sum((1, 2))
    guard = np.where(scores[:, 0, 0], both, -1).argmax()
    return (
        len(valid),
        res,
        both.max(),
        scores[:, 0, 0].sum(),
        scores[:, 0, 1:].sum(1).min(),
    ), np.stack([scores[0], scores[res], scores[cost], scores.mean(0), scores[best], scores[guard]])


for engine in ("python", "js"):
    stats, values = zip(*(evaluate(c["id"], engine) for c in cases))
    count, res, maximum, clean, worst = np.array(stats).T
    s = np.array(values)
    print(
        engine,
        "viable histogram",
        np.bincount(count.astype(int)),
        "changed",
        sum(res != 0),
        "no shared clean",
        sum(clean == 0),
        "dual ceiling",
        maximum.sum(),
    )
    for j, name in enumerate(["fast", "resilient", "penalty", "random", "oracle", "guardedDual"]):
        a = s[:, j, 0, 1:]
        diff = (a - s[:, 0, 0, 1:]).sum(1)
        print(
            name,
            "cross clean, scaled, fixed, total, own total",
            *s[:, j, 0, :1].sum(0),
            a[:, :8].sum(),
            a[:, 8:].sum(),
            a.sum(),
            s[:, j, 1, 1:].sum(),
            "better/worse",
            sum(diff > 0),
            sum(diff < 0),
        )
    print("variable", sum(worst < s[:, 4, 0, 1:].sum(1)))
    print("cross fast/resilient/oracle by condition", s[:, [0, 1, 4], 0, 1:].sum(0).astype(int))
    print("by kind")
    for k in sorted(set(c["kind"] for c in cases)):
        print(k, s[[c["kind"] == k for c in cases], :, 0, 1:].sum((0, 2)))
    # Resample entire labels, retaining all six payloads and paired masks.
    delta = (s[:, 1, 0, 1:] - s[:, 0, 0, 1:]).reshape(36, -1).mean(1)
    print(
        "paired pp and bootstrap interval",
        100 * delta.mean(),
        100
        * np.percentile(np.random.default_rng(432).choice(delta, (10000, 36)).mean(1), [2.5, 97.5]),
    )
    missed = np.flatnonzero(s[:, 0, 0, 0] == 0)
    print(
        "fast cross-clean misses and stressed gains",
        [(int(i), int((s[i, 1, 0, 1:] - s[i, 0, 0, 1:]).sum())) for i in missed],
    )
    print(
        "fast/resilient cross counts excluding misses", s[s[:, 0, 0, 0] == 1, :2, 0, 1:].sum((0, 2))
    )
    print("guarded clean", s[:, 5, 0, 0].sum())
print(
    "different levels", sum((r["pythonWinner"] == "") != (r["jsWinner"] == "") for r in rows) // 16
)
