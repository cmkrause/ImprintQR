import csv, statistics, math
from pathlib import Path

root = Path(__file__).parent


def stats(values):
    return (
        round(statistics.median(values), 1),
        sorted(values)[math.ceil(0.95 * len(values)) - 1],
        max(values),
    )


def read(name):
    with (root / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


for name in ["old", "base", "after"]:
    if not (root / (name + ".csv")).exists():
        continue
    rows = read(name)
    if len(rows) != 144:
        continue
    for engine in ("python", "browser"):
        for profile in ("fast", "resilient"):
            g = [r for r in rows if r["profile"] == profile and r["runtime"] == engine]
            print(
                name,
                engine,
                profile,
                stats([float(r["ms"]) for r in g]),
                "timer",
                stats([float(r["gap"]) for r in g]),
            )
    if name == "after":
        for x, y in zip(rows, read("base"), strict=True):
            for k in x.keys() - {"gap", "ms"}:
                assert x[k] == y[k], (x, y)
        print("All selections unchanged")
worker = read("worker")
assert len(worker) == 72
for profile in ("fast", "resilient"):
    g = [r for r in worker if r["profile"] == profile]
    print(
        "worker",
        profile,
        stats([float(r["ms"]) for r in g]),
        "timer",
        stats([float(r["gap"]) for r in g]),
    )
for w, b in zip(
    worker, [r for r in read("base") if r["runtime"] == "browser"], strict=True
):
    assert all(w[k] == b[k] for k in w.keys() - {"ms", "gap"})
