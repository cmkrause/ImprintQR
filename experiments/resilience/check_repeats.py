"""Compare outcomes by design. Repeated images are not independent designs."""

from repeat import rows, root, winners, csv, cases, rules
import numpy as np

with (root / "repeat.csv").open() as f:
    data = {(int(r["id"]), int(r["mask"])): r for r in csv.DictReader(f)}
print(
    "grids",
    len(data),
    "wrong",
    sum(v.count("X") for r in data.values() for v in r.values()),
)
for e, (k, old) in enumerate([("js", "jsqr"), ("zx", "zx")]):

    def read(rule):
        m = [p[rule] if rule != "plain" else -1 for p in winners[e]]
        tested = [data[i, x] for i, x in enumerate(m)]
        basic = np.array([[b == "1" for b in r[k + "Basic"]] for r in tested])
        outcomes = np.array(
            [[[b == "1" for b in r[k + str(j)]] for j in (1, 2, 3)] for r in tested]
        )
        prev = (
            np.array([rows[i * 8 + x][old][1:].count("1") for i, x in enumerate(m)])
            if rule != "plain"
            else None
        )
        return basic, outcomes, prev

    print(k)
    for rule in rules + ["plain"]:
        basic, outcomes, prev = read(rule)
        scores = outcomes.sum((1, 2))
        print(
            rule,
            "basic misses",
            (~basic).sum(0),
            "scores",
            outcomes.sum((0, 2)),
            scores.sum(),
            "scaled/fixed",
            outcomes.reshape(216, 3, 2, 8).sum((0, 1, 3)),
        )
        if rule in ("B", "plain"):
            print(
                "basic misses",
                [
                    (i, data[i, winners[e][i]["B"] if rule == "B" else -1][k + "Basic"])
                    for i in np.flatnonzero(~basic.all(1))
                ],
            )
            print(
                "worst",
                [
                    (int(i), int(scores[i]), cases[i]["kind"])
                    for i in np.argsort(scores)[:6]
                ],
                "conditions",
                (~outcomes).sum((0, 1)),
            )
    b, obs, prev = read("B")
    for ref in ["fast", "A"]:
        _, test, oldref = read(ref)
        gain = obs.sum((1, 2)) - test.sum((1, 2))
        earlier = prev - oldref
        print(
            ref,
            "wins losses",
            sum(gain > 0),
            sum(gain < 0),
            "78",
            gain[78],
            "by payload",
            gain.reshape(-1, 6).sum(0),
        )
        print(
            "original losses -> repeats",
            [(int(i), int(gain[i])) for i in np.flatnonzero(earlier < 0)],
        )
        print(
            "original loss cohort gain",
            gain[earlier < 0].sum(),
            "new delta",
            gain.sum(),
            "CI pp",
            np.percentile(
                np.random.default_rng(432)
                .choice(gain.reshape(36, 6).mean(1), (10000, 36))
                .mean(1)
                * 100
                / 48,
                [2.5, 97.5],
            ),
        )
        if ref == "fast":
            print(
                "persistent losses by stress",
                (obs[earlier < 0].astype(int) - test[earlier < 0]).sum((0, 1)),
            )
            print("reduction", gain.sum() / (~test).sum())
    plain = read("plain")[1]
    print(
        "B only misses, shared misses, plain only misses",
        (~obs & plain).sum(),
        (~obs & ~plain).sum(),
        (obs & ~plain).sum(),
    )
    print(
        "B all-fail designs",
        sum(~obs.any((1, 2))),
        "all-pass designs",
        sum(obs.all((1, 2))),
    )
    print("A vs B: seed differences", (obs.astype(int) - read("A")[1]).sum((0, 2)))
with (root / "sizes.csv").open() as f:
    sizes = list(csv.DictReader(f))
assert len(sizes) == 216
for col in ("Bzx", "Bjs", "plainZX", "plainJS"):
    print(
        col,
        "1/2/3/5/10/12",
        np.array([[bit == "1" for bit in r[col]] for r in sizes]).sum(0),
        "wrong",
        sum(r[col].count("X") for r in sizes),
    )
for rule in rules:
    selected = {(i, p[rule]) for engine in winners for i, p in enumerate(engine)}
    negative = {(i, m) for i, m in selected if int(rows[8 * i + m]["weakest"]) < 0}
    missed = {
        (i, m)
        for i, m in selected
        if "0" in data[i, m]["jsBasic"][:4] + data[i, m]["zxBasic"][:4]
    }
    print(rule, "negative", sorted(negative), "clean misses", sorted(missed))
