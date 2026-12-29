"""Regenerate paired tables from the archived rows, with no URL dependencies."""

import csv, statistics as st
from pathlib import Path
from collections import Counter, defaultdict

root = Path(__file__).resolve().parent


def read(f):
    with open(root / (f + ".csv")) as fd:
        return list(csv.DictReader(fd))


def save(f, header, rows):
    with open(root / (f + ".csv"), "w") as fd:
        w = csv.writer(fd, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def key(r):
    return r["id"], r["art"]


def variant(r):
    return "pool" if r["name"].startswith("pool_") else r["name"]


js = {(key(r), variant(r)): r for r in read("js")}
rows = read("trial")
compact = {key(r): r for r in read("compact")}
buckets = defaultdict(dict)
for r in rows:
    assert r["name"] != "failed"
    k = key(r)
    name = variant(r)
    if name in ["base", "pool", "grow"]:
        for mode in ["clean", "w144", "w192", "p3"]:
            r[mode] += js[k, name][mode]
    buckets[k][name] = r
assert len(buckets) == 376 and len(js) == 1128 and len(compact) == 376
results = []
geometry = []
for cohort in ["archive", "campaign"]:
    cases = [
        v
        for v in buckets.values()
        if (v["base"]["source"] == "campaign") == (cohort == "campaign")
    ]
    print(cohort, len(cases))
    for d in cases:
        d["strict"] = (
            d["pool"]
            if int(d["pool"]["spare"]) > int(d["base"]["spare"])
            else d["base"]
        )
    print("encoding choices", Counter(d["pool"]["name"] for d in cases))
    print(
        "saved bits / smaller capacity / verified",
        *[
            sum(int(compact[key(d["base"])][f]) > 0 for d in cases)
            for f in ("bits_saved", "new_capacity", "passes")
        ]
    )
    print(
        "earlier grid at any EC",
        sum(
            any(
                r["phase"] == "grid" and int(r["v"]) < int(d["base"]["v"])
                for r in d.values()
            )
            for d in cases
        ),
    )
    for n in ["base", "pool", "grow", "strict"]:
        S = [d[n] for d in cases]
        print(
            n,
            "median ms",
            st.median(float(r["ms"]) for r in S),
            "mean spare",
            round(st.mean(int(r["spare"]) for r in S), 2),
            "higher reserve",
            sum(int(d[n]["spare"]) > int(d["base"]["spare"]) for d in cases),
            "grew",
            sum(d[n]["v"] != d["base"]["v"] for d in cases),
        )
        for mode in ["clean", "w144", "w192", "p3"]:
            for idx, label in enumerate(["ZXing", "ZBar", "OpenCV", "jsQR", "all4"]):

                def good(r):
                    return r[mode] == "1111" if idx == 4 else r[mode][idx] == "1"

                pairs = Counter((good(d["base"]), good(d[n])) for d in cases)
                results.append(
                    (
                        cohort,
                        n,
                        mode,
                        label,
                        len(S),
                        sum(map(good, S)),
                        pairs[False, True],
                        pairs[True, False],
                    )
                )
        if n == "base":
            for (
                mode
            ) in "clean w144 w192 p3 shift144 shift192 p4 strong3 strong4 shiftStrong4 r90 r180 lanczos144".split():
                for name in ["base", "plain"]:
                    geometry.append(
                        (
                            cohort,
                            name,
                            mode,
                            len(S),
                            *[
                                sum(d[name][mode][j] == "1" for d in cases)
                                for j in range(3)
                            ],
                            sum(d[name][mode][:3] == "111" for d in cases),
                        )
                    )
    print("total extra masks", sum(int(d["pool"]["masks"]) for d in cases))
    for mode in ["clean", "w144", "w192", "p3"]:
        print(
            "ranked choice ceiling",
            mode,
            *[
                sum(
                    any(
                        r[mode][:3] == "111"
                        for r in d.values()
                        if r["name"] == "base" or r["phase"] == ph
                    )
                    for d in cases
                )
                for ph in ["none", "encode", "grid"]
            ]
        )
save("paired", "cohort rule mode reader n exact gains losses", results)
save("geometry", "cohort rule mode n ZXing ZBar OpenCV all3", geometry)
for campaign in (False, True):
    small = [r for r in read("rescue") if (r["source"] == "campaign") == campaign]
    print(
        "One version down",
        campaign,
        len(small),
        Counter(r["byte_pass"] for r in small),
        Counter(r["name"] for r in small),
    )
    print(
        "reserve maintained",
        sum(int(r["spare"]) >= int(buckets[key(r)]["base"]["spare"]) for r in small),
    )
    for mode in ["clean", "w144", "w192"]:
        print(
            mode,
            Counter(
                (buckets[key(r)]["base"][mode][:3] == "111", r[mode] == "111")
                for r in small
            ),
        )
    cases = [
        v for v in buckets.values() if (v["base"]["source"] == "campaign") == campaign
    ]
    print(
        "144 to 192",
        Counter(
            (v["base"]["w144"] == "1111", v["base"]["w192"] == "1111") for v in cases
        ),
    )
    print("split_only, trigger if spare rises")
    for rule in ("split", "reserve"):
        for mode in ["clean", "w144", "w192"]:

            def choose(d):
                b = d["base"]
                if rule == "reserve":
                    return d["pool"] if int(d["pool"]["spare"]) > int(b["spare"]) else b
                return min(
                    [b] + [r for n, r in d.items() if n.startswith("split")],
                    key=lambda r: (-int(r["spare"]), int(r["words"])),
                )

            print(
                rule,
                mode,
                Counter(
                    (v["base"][mode][:3] == "111", choose(v)[mode][:3] == "111")
                    for v in cases
                ),
            )

rescued = read("rescue")
limits = read("limits")
extras = read("extra")
assert len(rescued) == 28 and len(limits) == 56 and len(extras) == 28
assert all(r["byte_pass"] == "0" for r in rescued)
assert all(r["rejected"] == "1" for r in limits)
assert all(r["reads"] == "11111111" for r in extras)
assert {key(r) for r in extras} == {key(r) for r in rescued} == {key(r) for r in limits}
print(
    "Constrained cases, exact at all scales in all four readers",
    sum(r["verified"] == "111" * 8 for r in limits if r["floor"] == "L"),
)
print(
    "Strict policy and enlargement comparison by URL, paired bootstrap of mean paired differences across both layouts"
)
import random

for cohort in ["archive", "campaign"]:
    for name, mode, bm in [
        ("strict", "clean", "clean"),
        ("strict", "w144", "w144"),
        ("strict", "w192", "w192"),
        ("base", "w192", "w144"),
    ]:
        values = defaultdict(list)
        for (uid, art), d in buckets.items():
            if (cohort == "campaign") != (d["base"]["source"] == "campaign"):
                continue
            values[uid].append(
                int(d[name][mode] == "1111") - int(d["base"][bm] == "1111")
            )
        assert all(len(x) == 2 for x in values.values())
        diff = [sum(x) / 2 for x in values.values()]
        rng = random.Random(1741)
        samples = sorted(
            sum(rng.choices(diff, k=len(diff))) * 100 / len(diff) for _ in range(5000)
        )
        print(
            cohort,
            name,
            mode,
            *(round(x, 2) for x in (st.mean(diff) * 100, samples[125], samples[4874]))
        )
