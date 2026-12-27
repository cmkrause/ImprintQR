"""Combine paired stress reruns with unchanged B outputs from Phase 3E.4c.1."""

from strict_report import pick, key
from strict import load
from repeat import winners

rows = load("strict.csv")
base = {(int(r["id"]), int(r["mask"])): r for r in load("repeat.csv")}
rerun = {
    (int(r["id"]), int(r["reserve"]), int(r["offset"])): r
    for r in load("strict-stress.csv")
}
for limit in range(3):
    tests = []
    for i in range(216):
        group = [r for r in rows if int(r["id"]) == i]
        choice = pick(group, limit)
        for j, offset in enumerate((10000, 20000, 30000), 1):
            if (i, limit, offset) not in rerun:
                m = winners[0][i]["B"]
                assert int(choice["growth"]) == 0 and int(choice["mask"]) == m
                tests.append([base[i, m][k + str(j)] for k in ("zx", "js")])
            else:
                tests.append([rerun[i, limit, offset][k] for k in ("zx", "js")])
    for decoder, bits in zip(("ZXing", "jsQR"), zip(*tests)):
        print(
            limit,
            decoder,
            "scaled, fixed, total, wrong",
            sum(b[:8].count("1") for b in bits),
            sum(b[8:].count("1") for b in bits),
            sum(b.count("1") for b in bits),
            sum(b.count("X") for b in bits),
        )
