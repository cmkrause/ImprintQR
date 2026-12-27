from pathlib import Path
import csv

with Path(__file__).with_name("results.csv").open() as f:
    rows = list(csv.DictReader(f))
keys = list(rows[0])[9:-1]
assert len(rows) == 111 and len(keys) == 12
screens = ["cpp", "jsqr", "zbar", "opencv", "aruco", "wechat"]
outside = [k for k in keys if k not in screens]


def count(group, readers, window, value="1"):
    return sum((r[k] or "")[window].count(value) for r in group for k in readers)


groups = {}
for arm in ["implicit", "eci", "retry"]:
    g = [r for r in rows if r["arm"] == arm and r["id"] != "47"]
    assert [int(r["id"]) for r in g] == list(range(36))
    groups[arm] = g
    print(
        arm,
        "refused",
        sum(r["version"] == "refused" for r in g),
        "screen",
        sum(r["screen"] == "1" for r in g),
        "full",
        sum(all(r[k][:3] == "111" for k in keys) for r in g),
        "primary",
        *[sum(int(r[k] or 0) for r in g) for k in ["js14", "cpp14"]]
    )
    for readers in [keys, outside]:
        print(
            len(readers),
            *[
                count(g, readers, s, v)
                for s in [slice(3), slice(3, None), slice(11, None)]
                for v in ["1", "X"]
            ]
        )
    print(
        "misses",
        [
            (r["id"], r["js14"], r["cpp14"])
            for r in g
            if r["js14"] != "14" or r["cpp14"] != "14"
        ],
    )
print("grids", sum(int(r["grids"]) for r in groups["eci"]))
for k in keys:
    print(
        k,
        *[
            (
                count(g, [k], slice(3)),
                count(g, [k], slice(3, None)),
                count(g, [k], slice(None), "X"),
            )
            for g in groups.values()
        ]
    )
print(
    "changes",
    [
        (a["id"], a["mask"], b["mask"])
        for a, b in zip(groups["eci"], groups["retry"])
        if a["mask"] != b["mask"]
    ],
)
for r in rows[:3]:
    print(
        47,
        r["arm"],
        r["mask"],
        count([r], keys, slice(3)),
        count([r], keys, slice(3, None)),
    )
