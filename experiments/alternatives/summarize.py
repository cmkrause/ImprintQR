"""Join the platform checks with clean eligibility and fixed selection rules."""

from trial import root, rows, targets, variants
from qrcode.util import lost_point
from collections import Counter
from statistics import median
from pathlib import Path
import csv, sys


def read(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


def write(name, header, items):
    with (root / name).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(items)


if len(sys.argv) > 1:
    common = None
    versions = []
    for path in sys.argv[1:]:
        results = read(Path(path).resolve())
        assert len(results) == 2421
        v = results[0]["version"]
        assert all(r.pop("version") == v for r in results)
        versions.append(v)
        if common is None:
            common = results
        assert common == results
    assert len(set(versions)) == 8
    write(
        "formats.csv",
        "file single strict_single multi strict_multi",
        [r.values() for r in common],
    )
    print(versions)
    sys.exit()

times = read("timing.csv")
for mode in ("production", "same", "all"):
    print(mode, median(float(r["ms"]) for r in times if r["mode"] == mode))
elig = read("eligibility.csv")
sdks = ["mlkit", "vision"]
checks = {}
for sdk in sdks:
    raw = read(sdk + ".csv")
    checks[sdk] = {r["file"]: r["status"] for r in raw}
    assert len(raw) == len(checks[sdk]) == 2416
    print(sdk, Counter(checks[sdk].values()))
tags = ["0", "90", "180", "270", "moderate", "strong", "fixed"]
trials = []
rules = []
details = []
for index, k in enumerate(targets()):
    base = int(rows[k]["version"])
    orig = int(rows[k]["mask"])
    group = "miss" if index % 2 == 0 else "control"
    for v in (base, base - 1, base + 1):
        candidates = []
        for m, g, *_ in variants(k, v):
            info = next(
                r
                for r in elig
                if r["key"] == k and int(r["version"]) == v and int(r["mask"]) == m
            )
            if info["eligible"] != "1":
                continue
            rank = (-int(info["margin"]), int(info["words"]), m)
            penalty = lost_point(
                [
                    [
                        299 * r + 587 * green + 114 * blue < 128000
                        for r, green, blue in line
                    ]
                    for line in g
                ]
            )
            strings = []
            for sdk in sdks:
                strings.append(
                    "".join(
                        checks[sdk][f"{k}-{v}-{m}-{t}.png"]
                        for t in tags[: 6 if v == base else 7]
                    )
                )
            a, b = strings
            ok = [
                int(a[0] == b[0] == "1"),
                int(a[:4] == b[:4] == "1111"),
                int(a[:6] == b[:6] == "111111"),
                int(a == b == "1" * len(a)),
            ]
            details.append([k, v, m, penalty, a, b])
            candidates.append((rank, penalty, ok))
        candidates.sort()
        trials.append(
            [
                group,
                k,
                v - base,
                len(candidates),
                *[sum(x[2][j] for x in candidates) for j in range(4)],
            ]
        )
        if not candidates:
            continue
        if v == base:
            assert candidates[0][0][-1] == orig
            policies = {
                "current": candidates[0],
                "next": candidates[min(1, len(candidates) - 1)],
                "penalty": min(candidates, key=lambda x: x[1]),
            }
        else:
            policies = {"higher" if v > base else "lower": candidates[0]}
        for name, (rank, _, ok) in policies.items():
            rules.append([group, k, name, v, rank[-1], *ok])
assert len(elig) == sum(
    1
    for k in targets()
    for v in range(int(rows[k]["version"]) - 1, int(rows[k]["version"]) + 2)
    for _ in variants(k, v)
)
write("candidates.csv", "key version mask penalty mlkit vision", details)
write("options.csv", "group key delta eligible native rotated matched all", trials)
write("rules.csv", "group key rule version mask native rotated matched all", rules)
for group in ("miss", "control"):
    for data in (trials, rules):
        for choice in dict.fromkeys(x[2] for x in data):
            subset = [x for x in data if x[0] == group and x[2] == choice]
            print(
                group,
                choice,
                len(subset),
                [sum(x[j] > 0 for x in subset) for j in range(-4, 0)],
            )
