"""Replay ranking rules without access to cross-decoder outcomes during selection."""

import csv
from pathlib import Path
import numpy as np

root = Path(__file__).parent


def load(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


def choose(valid):
    # Input tuples are mask, damaged words, minimum margin, all margins, penalty, native score.
    def a(t):
        return (t[1], -t[2], t[0])

    def simulated(t):
        return (-t[5], t[4], t[0])

    shortlist = sorted(valid, key=a)[:3]
    rules = dict(
        fast=valid[0],
        current=min(valid, key=simulated),
        words=min(valid, key=lambda t: (t[1], t[0])),
        A=min(valid, key=a),
        B=min(valid, key=lambda t: (-t[2], t[1], t[0])),
        C=min(valid, key=lambda t: (t[1] - 2 * t[2], t[4], t[0])),
        D=min(valid, key=lambda t: (tuple(-x for x in sorted(t[3])), t[1], t[0])),
        E=min(shortlist, key=simulated),
        F=min(shortlist, key=lambda t: (t[4], t[0])),
    )
    return {k: t[0] for k, t in rules.items()}


rows = load("masks.csv")
assert len(rows) == 1728
for name in ["damage.csv", "profiles.csv"]:
    for r, d in zip(rows, load(name), strict=True):
        assert (r["id"], r["mask"]) == (d["id"], d["mask"])
        r.update(d)
winners = []
for own, other, score, winner in [
    ("zx", "jsqr", "pyScore", "pythonWinner"),
    ("jsqr", "zx", "jsScore", "jsWinner"),
]:
    picks = []
    for i in range(216):
        g = rows[8 * i : 8 * i + 8]
        assert [(int(r["id"]), int(r["mask"])) for r in g] == [(i, m) for m in range(8)]
        valid = [
            (
                m,
                int(r["words"]),
                int(r["weakest"]),
                list(map(int, r["margins"].split())),
                int(r["penalty"]),
                int(r[score]),
            )
            for m, r in enumerate(g)
            if r[own][0] == "1"
        ]
        selection = choose(valid)
        assert selection["current"] == int(g[0][winner]), (i, own, selection)
        picks.append(selection)
    winners.append(picks)
    print(own, "clean scaled fixed total wins losses gain78 ownTotal bootstrapPP")
    for key in picks[0]:

        def results(rule, decoder):
            return np.array(
                [
                    [int(b == "1") for b in rows[8 * i + p[rule]][decoder]]
                    for i, p in enumerate(picks)
                ]
            )

        s = results(key, other)
        gains = (s[:, 1:] - results("fast", other)[:, 1:]).sum(1)
        ci = np.percentile(
            np.random.default_rng(432)
            .choice(gains.reshape(36, 6).mean(1), (10000, 36))
            .mean(1)
            * 100
            / 16,
            [2.5, 97.5],
        )
        print(
            key,
            s[:, 0].sum(),
            s[:, 1:9].sum(),
            s[:, 9:].sum(),
            s[:, 1:].sum(),
            sum(gains > 0),
            sum(gains < 0),
            gains[78],
            results(key, own)[:, 1:].sum(),
            ci.round(2),
        )
        if key in ["A", "B", "D"]:
            print("by payload", gains.reshape(36, 6).sum(0))
for rule in picks[0]:
    print(
        rule,
        "same masks across engines",
        sum(a[rule] == b[rule] for a, b in zip(*winners)),
    )
for engine in winners:
    print("A/B disagreements", sum(a["A"] != a["B"] for a in engine))
