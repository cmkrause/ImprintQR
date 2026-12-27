import csv
from pathlib import Path

root = Path(__file__).resolve().parent


def records(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def key(r, proxy=False):
    return tuple(
        int(r[k])
        for k in (
            ["id", "proxyMask", "proxyX", "proxyY"]
            if proxy
            else ["id", "mask", "x", "y"]
        )
    )


baseline = [
    (int(r["id"]), int(r["mask"]), 0, 0)
    for r in records(root.parent / "validation/outcomes.csv")
    if r["engine"] == "py" and r["mode"] == "resilient"
]
names = list(records(root / "checks.csv")[0])[4:-1]
plans = list(dict.fromkeys(r["policy"] for r in records(root / "search.csv")))
assert len(names) == 11 and len(baseline) == 72
from statistics import median

readers = names + ["quirc"]


def history_rows(file):
    return [
        r
        for r in records(root.parent / "compatibility" / file)
        if r["mode"] == "resilient"
    ]


data = {
    b: r | s
    for b, r, s in zip(baseline, history_rows("panel.csv"), history_rows("quirc.csv"))
}
for file in ["checks.csv", "widechecks.csv"]:
    if (root / file).exists():
        for r in records(root / file):
            data[key(r)] = r


def stats(group):
    clean = [sum(data[q][k][:3].count("1") for k in readers) for q in group]
    stress = [sum(data[q][k][3:].count("1") for k in readers) for q in group]
    return [
        sum(bool(x or y) for i, m, x, y in group),
        sum(c == 36 for c in clean),
        sum(clean),
        sum(stress),
        sum(
            all(data[q][k][:3] == "111" for k in ["zbar", "opencv", "aruco"])
            for q in group
        ),
        sum(data[q][k][:3].count("1") for q in group for k in ["cpp", "jsqr"]),
    ]


def summarize(file, proxy=False):
    rows = records(root / file)
    assert len(rows) == 504
    for name in plans:
        group = [key(r, proxy) for r in rows if r["policy"] == name]
        assert [q[0] for q in group] == list(range(72))
        print(name, *stats(group))
        if name == "disk3":
            for q in group:
                if q != baseline[q[0]] and not proxy:
                    print(q, stats([baseline[q[0]]]), stats([q]))


if __name__ == "__main__":
    print("base", stats(baseline))
    for f in ["search.csv", "js.csv"]:
        print(
            f,
            [
                round(
                    median(
                        float(r["ms"]) for r in records(root / f) if r["policy"] == name
                    ),
                    2,
                )
                for name in plans
            ],
        )
    summarize("search.csv")
    summarize("search.csv", True)
    if (root / "widechecks.csv").exists():
        summarize("wide.csv")
