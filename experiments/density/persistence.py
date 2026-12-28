"""List registration-sensitive and persistent misses without pooling repetitions."""

from pathlib import Path
import csv

root = Path(__file__).resolve().parent
cases = list(csv.DictReader((root / "cases.csv").open()))
with (root / "persistence.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "sdk key group version moderate strong controls moderate4 strong3".split()
    )
    for sdk in ("mlkit", "vision"):
        reads = {
            r["file"]: r["status"] for r in csv.DictReader((root / f"{sdk}.csv").open())
        }
        for r in cases:

            def seq(tags):
                return "".join(reads[r["key"] + "-" + t + ".png"] for t in tags)

            w.writerow(
                [
                    sdk,
                    r["key"],
                    r["group"],
                    r["version"],
                    seq(["p300r83", "a300r83", "p350r83", "p400r83", "p500r83"]),
                    seq(["p400r120", "a400r120", "p500r120"]),
                    seq(["m300r83", "m400r120"]),
                    seq(["p400r83", "a400r83"]),
                    seq(["p300r120", "a300r120"]),
                ]
            )
