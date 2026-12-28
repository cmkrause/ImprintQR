"""Local timing, reserve, and production clean checks, independent of SDK labels."""

from trial import root, targets, variants, case, rows, core
from time import perf_counter
import csv, random


def evaluate(k, mode):
    r = rows[k]
    base = int(r["version"])
    if mode == "production":
        _, data, label, style, colors = case(int(r["id"]))
        opts = (
            dict(min_version=base, max_version=base, min_error_correction="H")
            if r["group"] == "fixed"
            else {}
        )
        q = core.generate(
            data, label.split("|"), colors=colors, background=style, **opts
        )
        assert (q.version, q.error_correction, q.mask) == (
            base,
            r["ec"],
            int(r["mask"]),
        )
        return []
    result = []
    for v in ([base] if mode == "same" else [base, base - 1, base + 1]):
        for m, g, data, margin, words, low in variants(k, v):
            ok = low > 0 and core._verified(g, data, 16, 4, True, {}, m)
            result.append((k, v, m, margin, words, low, int(ok)))
    return result


if __name__ == "__main__":
    rng = random.Random(441)
    keys = list(targets())
    results = {}
    with (root / "timing.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["key", "mode", "repeat", "ms"])
        for rep in range(4):
            work = [(k, mode) for k in keys for mode in ("production", "same", "all")]
            rng.shuffle(work)
            for k, mode in work:
                start = perf_counter()
                a = evaluate(k, mode)
                ms = (perf_counter() - start) * 1000
                if mode == "all":
                    assert results.setdefault(k, a) == a
                if rep:
                    w.writerow([k, mode, rep, round(ms, 3)])
    with (root / "eligibility.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("key version mask margin words minimum eligible".split())
        for k in keys:
            w.writerows(results[k])
