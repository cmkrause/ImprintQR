import csv, statistics, math
from pathlib import Path

root = Path(__file__).resolve().parent


def rows(name):
    with (root / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def stats(values):
    return tuple(
        round(v, 1)
        for v in [
            statistics.median(values),
            sorted(values)[math.ceil(0.95 * len(values)) - 1],
        ]
    )


def paired(r):
    return tuple(
        r[k]
        for k in [
            "id",
            "profile",
            "repeat",
            "version",
            "ec",
            "mask",
            "reserve",
            "words",
        ]
    )


runtime = rows("py")
assert len(runtime) == 144
print(
    "identical",
    sum(
        a["mask"] == b["mask"] and a["version"] == b["version"] and a["ec"] == b["ec"]
        for a, b in zip(runtime[:72:2], runtime[1:72:2])
    ),
)
for engine in ["py", "browser"]:
    records = rows(engine)
    assert list(map(paired, runtime)) == list(map(paired, records))
    for profile in ["fast", "resilient"]:
        g = [r for r in records if r["profile"] == profile]
        print(
            engine,
            profile,
            "reserve",
            stats([int(r["reserve"]) for r in g]),
            "min",
            min(int(r["reserve"]) for r in g),
        )
        for fmt in ["", "png", "svg"]:
            values = [
                statistics.mean(
                    float(r["generate"]) + (float(r[fmt]) if fmt else 0)
                    for r in g
                    if int(r["id"]) == i
                )
                for i in range(36)
            ]
            print(fmt or "generate", stats(values))
if (root / "scans.csv").exists():
    records = rows("scans")
    assert len(records) == 72
    keys = list(records[0])[2:]
    for profile in ["fast", "resilient"]:
        g = [r for r in records if r["profile"] == profile]
        print(
            profile, "all clean", sum(all(r[k][:3] == "111" for k in keys) for r in g)
        )
        for k in [None, *keys]:
            scores = [r[t] for r in g for t in ([k] if k else keys)]
            print(
                k or "total",
                *[
                    sum(s[sl].count(v) for s in scores)
                    for sl in [slice(3), slice(3, None), slice(11, None)]
                    for v in "1X"
                ]
            )
    fast = [r for r in records if r["profile"] == "fast"]
    ranked = [r for r in records if r["profile"] == "resilient"]
    for sl in (slice(3), slice(3, None)):
        diff = [
            sum(b[k][sl].count("1") - a[k][sl].count("1") for k in keys)
            for a, b in zip(fast, ranked)
        ]
        print(
            "ranked wins, ties, losses",
            sum(x > 0 for x in diff),
            diff.count(0),
            sum(x < 0 for x in diff),
        )
for field in ["reserve", "words"]:
    a, b = (
        [int(r[field]) for r in runtime if r["profile"] == p and r["repeat"] == "0"]
        for p in ["fast", "resilient"]
    )
    print(
        field,
        "higher, equal, lower",
        *[sum((y > x) - (y < x) == sign for x, y in zip(a, b)) for sign in [1, 0, -1]]
    )
