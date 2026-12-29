"""Recompute the published summaries using only the CSVs and Python 3.10+."""

from collections import Counter, defaultdict
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent


def load(name):
    with (ROOT / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def save(name, header, rows):
    with (ROOT / (name + ".csv")).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def reproduction():
    rows = load("replication")
    assert len(rows) == len({(r["cell"], r["reader"]) for r in rows}) == 907 * 4
    for r in rows:
        assert int(r["original"]) + int(r["gains"]) - int(r["losses"]) == int(
            r["replay"]
        )
        assert len(r["mismatch_samples"].split()) == int(r["gains"]) + int(r["losses"])
    for name in [*readers, "total"]:
        data = [r for r in rows if name in (r["reader"], "total")]
        assert len(data) == (907 if name != "total" else 3628)
        yield [
            name,
            len(data) * 16,
            *[
                sum(int(r[c]) for r in data)
                for c in ["original", "replay", "gains", "losses"]
            ],
        ]


def photo_results(correct=False):
    rows = load("photos")
    assert (
        len(rows)
        == len({(r["category"], r["image"], r["reader"]) for r in rows})
        == 536 * 4
    )
    if correct:
        key = lambda r: (r["category"], r["image"], r["reader"])
        update = {key(r): r for r in load("stored")}
        assert len(update) in (92, 96) and set(update) <= set(map(key, rows))
        if len(update) == 92:
            assert all(k[:2] != ("lots", "image001") for k in update)
            rows = [r for r in rows if key(r)[:2] != ("lots", "image001")]
        rows = [update.get(key(r), r) for r in rows]
    groups = sorted(set(r["category"] for r in rows))
    assert len(groups) == 16
    for group in ["all", "excluding_lots", *groups]:
        for name in ["pyzbar", "opencv", "wechat", "zxingcpp"]:
            data = [
                r
                for r in rows
                if (
                    group in ("all", r["category"])
                    or (group == "excluding_lots" and r["category"] != "lots")
                )
                and r["reader"] == name
            ]
            assert all(
                0 <= int(r["with_text"]) <= int(r["matched"]) <= int(r["symbols"])
                for r in data
            )
            yield [
                group,
                name,
                len(data),
                *[
                    sum(int(r[c]) for r in data)
                    for c in ["symbols", "matched", "with_text", "extra"]
                ],
                sum(bool(r["error"]) for r in data),
            ]


readers = ["zbar", "opencv", "wechat", "zxing"]


def paired():
    rows = load("reads")
    conditions = ["clean", "p3", "p4", "p6", "p8", "w192"]
    panel = load("panel")
    assert len(panel) == 24 and len(set(r["source"] for r in panel)) == 12
    keys = {
        (str(i), m, str(j))
        for m in conditions
        for i in range(24)
        for j in range(1 if m == "clean" else 16)
    }
    assert len(rows) == len(keys) and keys == {
        (r["id"], r["condition"], r["sample"]) for r in rows
    }
    assert all(len(r[a]) == 4 and set(r[a]) <= set("10X") for a in "IMN" for r in rows)
    studio = load("studio")
    assert len(studio) == len(rows)
    for r, jr in zip(rows, studio):
        assert all(r[k] == jr[k] for k in ("id", "condition", "sample"))
        for a in "IMN":
            assert jr[a] in ("1", "0", "X")
            r[a] += jr[a]
    for group in ["all", "openqr", "campaign"]:
        for mode in conditions:
            subset = [
                r
                for r in rows
                if r["condition"] == mode
                and group in ("all", "openqr" if int(r["id"]) < 6 else "campaign")
            ]
            for j, reader in enumerate(readers + ["jsQR", "all_openqr"]):

                def ok(r, a):
                    return r[a][:4] == "1111" if j == 5 else r[a][j] == "1"

                def transitions(a):
                    return [
                        sum(ok(r, "I") and not ok(r, a) for r in subset),
                        sum(not ok(r, "I") and ok(r, a) for r in subset),
                    ]

                yield [
                    group,
                    mode,
                    reader,
                    len(subset),
                    *[sum(ok(r, a) for r in subset) for a in "IMN"],
                    *transitions("M"),
                    *transitions("N"),
                ]


def cases():
    panel = load("panel")
    capture = load("reads")
    for p in panel:
        for mode in ("clean", "p3", "p4", "p6", "p8", "w192"):
            rows = [r for r in capture if r["id"] == p["id"] and r["condition"] == mode]
            for j, name in enumerate(readers):
                yield [
                    p["id"],
                    p["source"],
                    mode,
                    name,
                    len(rows),
                    *[sum(r[a][j] == "1" for r in rows) for a in "IMN"],
                ]


if __name__ == "__main__":
    save(
        "agreement", "reader attempts published reproduced gains losses", reproduction()
    )
    save(
        "paired", "group mode reader frames I M N gain_M loss_M gain_N loss_N", paired()
    )
    save("cases", "id source mode reader frames I M N", cases())
    save(
        "categories",
        "category reader images symbols matched with_text extra errors",
        photo_results(),
    )
    save(
        "aligned",
        "category reader images symbols matched with_text extra errors",
        photo_results(True),
    )
    print(
        "Studio nonmatches",
        {a: sum(r[a].count("X") for r in load("studio")) for a in "IMN"},
    )
    print(
        "Nonmatching outputs by arm",
        {a: sum(r[a].count("X") for r in load("reads")) for a in "IMN"},
    )
    ids = {r["id"] for r in load("geometry") if int(r["alignment_flips"])}
    assert len(ids) == 15
    for m in ("p4", "p6"):
        for changed in [True, False]:
            sample = [
                r
                for r in load("reads")
                if r["condition"] == m and (r["id"] in ids) == changed
            ]
            print(
                m,
                "alignment changed",
                changed,
                len(sample),
                [sum(r[a] == "1111" for r in sample) for a in "IMN"],
            )
