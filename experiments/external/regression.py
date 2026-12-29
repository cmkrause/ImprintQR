"""Check the frozen successful surfaces and optionally require constrained recovery."""

from pathlib import Path
import csv, hashlib, sys
from concurrent.futures import ProcessPoolExecutor
from imprintqr import core

root = Path(__file__).resolve().parent


def rows(name):
    with (root.parent / "variants" / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def key(r):
    return r["id"], r["art"]


def check(task):
    r, s, cap, require = task
    label = r["label"].split("|")
    opts = dict(colors=r["color"], background=r["style"])
    q = core.generate(s, label, **opts)
    assert (q.version, q.error_correction, q.mask) == (
        int(r["v"]),
        r["ec"],
        int(r["mask"]),
    ), key(r)
    assert q.diagnostics.weakest_margin == int(r["spare"])
    if cap:
        try:
            small = core.generate(s, label, max_version=cap, **opts)
        except (core.CapacityError, core.GenerationError):
            assert not require, key(r)
        else:
            assert (
                require
                and small.version <= cap
                and small.data == s
                and small.diagnostics.weakest_margin > 0
            )
            assert all(
                core._decodes_exactly(core._render(small.matrix, j, 4), s)
                for j in [3, 4, 5, 6, 8, 10, 12, 16]
            )
    digest = hashlib.sha256(core._render(q.matrix, 1, 4).tobytes()).hexdigest()
    return [*key(r), cap or "", digest]


if __name__ == "__main__":
    assert __debug__
    urls = {i: s for i, src, s in csv.reader(open(sys.argv[1]))}
    assert len(urls) == 188 and all(
        hashlib.sha256(s.encode()).hexdigest()[:16] == i for i, s in urls.items()
    )
    require = "--recover" in sys.argv
    caps = {key(r): int(r["v"]) for r in rows("rescue")}
    assert len(caps) == 28
    tasks = [
        (r, urls[r["id"]], caps.get(key(r)), require)
        for r in rows("trial")
        if r["name"] == "base"
    ]
    assert len(tasks) == 376
    with ProcessPoolExecutor(4) as pool:
        values = list(pool.map(check, tasks))
    assert sum(bool(r[2]) for r in values) == 28
    if "--baseline" in sys.argv:
        assert core.ALGORITHM_VERSION == "0.7" and not require
        with open("baseline.csv", "x") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["id", "art", "test_max_version", "rgb_sha256"])
            w.writerows(values)
    else:
        with (root / "baseline.csv").open() as f:
            assert list(csv.reader(f))[1:] == [list(map(str, v)) for v in values]
    print("Verified 376 original designs and 28 ceiling cases")
