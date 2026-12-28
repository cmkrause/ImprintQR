"""Run the local panel or validate the downloaded GitHub Actions CSVs."""

from frames import root, tags, specs, case
from readers import scan
from concurrent.futures import ProcessPoolExecutor
import sys, csv
from pathlib import Path

cases = list(csv.DictReader((root / "cases.csv").open()))
assert [(int(r["id"]), r["group"]) for r in cases] == [(i, g) for i, g, v in specs()]


def expected(shard):
    return [
        (f"{r['key']}-{tag}.png", case(int(r["id"]))[1])
        for r in cases[shard::3]
        for tag in tags
    ]


if __name__ == "__main__":
    if sys.argv[1] == "panel":
        tasks = []
        for j in range(3):
            folder = Path(sys.argv[2] + str(j))
            rows = list(csv.reader((folder / "cases.tsv").open(), delimiter="\t"))
            assert list(map(tuple, rows)) == expected(j)
            tasks.extend((folder, n, d) for n, d in rows)
        with ProcessPoolExecutor(5) as pool, (root / "panel.csv").open("w") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["file", "reads"])
            w.writerows(pool.map(scan, tasks, chunksize=8))
    else:
        for sdk in ("mlkit", "vision"):
            records = []
            for j in range(3):
                rows = list(
                    csv.DictReader((Path(sys.argv[1]) / f"{sdk}-{j}.csv").open())
                )
                assert [r["file"] for r in rows] == [n for n, d in expected(j)]
                assert all(r["status"] in ("0", "1", "X") for r in rows)
                records.extend((r["file"], r["status"]) for r in rows)
            assert len(dict(records)) == 9728
            with (root / f"{sdk}.csv").open("w") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["file", "status"])
                w.writerows(records)
