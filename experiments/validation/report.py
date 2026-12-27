"""Predeclared paired comparison, grouped by complete imprint."""

import csv, json
from pathlib import Path
from collections import Counter
import numpy as np

root = Path(__file__).parent
cases = list(
    map(json.loads, (root.parent / "resilience/holdout.jsonl").read_text().splitlines())
)
labels = [tuple(c["imprint"]) for c in cases]
groups = list(dict.fromkeys(labels))
assert len(groups) == 12 and set(Counter(labels).values()) == {6}
idx = np.array([[i for i, x in enumerate(labels) if x == g] for g in groups])
sample = np.random.default_rng(432).integers(0, len(groups), (10000, len(groups)))
with (root / "outcomes.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 432


def grid(r):
    return tuple(r[k] for k in ["version", "ec", "mask"])


def summary(x):
    return np.percentile(x, [2.5, 97.5]).round(3)


for engine in ["py", "js"]:
    tests = {}
    for mode in ["legacy", "fast", "resilient"]:
        g = [r for r in rows if r["engine"] == engine and r["mode"] == mode]
        assert [int(r["id"]) for r in g] == list(range(72))
        trials = np.array([[x == "1" for x in r["stress"]] for r in g]).reshape(
            72, 3, 2, 8
        )
        tests[mode] = g, trials
        print(
            engine,
            mode,
            "generated",
            sum(not r["error"] for r in g),
            "art/grid errors",
            [
                r["id"]
                for r in g
                if r["art"] != "1"
                or r["grid"] != "1"
                or r["pngMismatch"]
                or r["svgMismatch"]
            ],
        )
        for start, end in [(2, 16), (0, 2)]:
            counts = Counter(
                "".join(
                    r[k][start:end]
                    for k in ("pngJS", "pngZX", "svgJS", "svgZX")
                    for r in g
                )
            )
            print(
                "clean",
                start + 1,
                end,
                counts,
                "problem IDs",
                [
                    r["id"]
                    for r in g
                    if any(
                        set(r[k][start:end]) != {"1"}
                        for k in ("pngJS", "pngZX", "svgJS", "svgZX")
                    )
                ],
            )
        print(
            "stress",
            trials.sum(),
            "fail",
            (~trials).sum(),
            "scaled/fixed",
            trials.sum((0, 1, 3)),
            "wrong",
            sum(r["stress"].count("X") for r in g),
            "median ms",
            np.median([float(r["ms"]) for r in g if r["ms"]]),
        )
        if engine == "py":
            others = [r for r in rows if r["engine"] == "js" and r["mode"] == mode]
            print(
                "generator differences",
                [
                    (a["id"], grid(a), grid(b))
                    for a, b in zip(g, others)
                    if grid(a) != grid(b)
                ],
            )
    cand, t = tests["resilient"]
    for control in ["legacy", "fast"]:
        prior, u = tests[control]
        gain = t.sum((1, 2, 3)) - u.sum((1, 2, 3))
        failures = (~u).sum((1, 2, 3))
        a = gain[idx].sum(1)[sample].sum(1)
        b = failures[idx].sum(1)[sample].sum(1)
        print(
            engine,
            control,
            "gain",
            gain.sum(),
            "rel",
            gain.sum() / failures.sum(),
            "CI",
            summary(100 * a[b > 0] / b[b > 0]),
            "pp",
            100 * gain.mean() / 48,
            summary(100 * a / 3456),
            "wins/loss/tie",
            sum(gain > 0),
            sum(gain < 0),
            sum(gain == 0),
            "grid changes",
            sum(grid(r) != grid(p) for r, p in zip(cand, prior)),
            "size changes",
            Counter(
                int(r["version"]) - int(p["version"])
                for r, p in zip(cand, prior)
                if r["version"] and p["version"]
            ),
        )
        print(
            "label gains",
            gain[idx].sum(1),
            "by seed",
            t.sum((0, 2, 3)) - u.sum((0, 2, 3)),
        )

fast, ranked = (tests[m][0] for m in ("fast", "resilient"))
print(
    "minimum margin changes",
    Counter(int(b["margin"]) - int(a["margin"]) for a, b in zip(fast, ranked)),
)
print("damaged words", [sum(int(r["words"]) for r in g) for g in (fast, ranked)])
