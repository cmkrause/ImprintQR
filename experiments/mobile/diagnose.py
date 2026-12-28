"""Summarize individual diagnostic reads separately from the paired experiment."""

import csv
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parent
changed = list(csv.DictReader((root / "changed.csv").open()))
assert len(changed) == 140
for sdk in ("mlkit", "vision"):
    path = root / f"{sdk}.csv"
    if not path.exists():
        continue
    reads = {r["file"]: r["status"] for r in csv.DictReader(path.open())}
    print(sdk)
    for i in [142, 811, 877, 910]:

        def seq(tags):
            return "".join(reads[f"{i}-{tag}.png"] for tag in tags)

        print(
            i,
            "scales",
            *[seq(f"clean-{a}-{s}" for s in (2, 3, 4, 5, 6, 8, 12)) for a in "INM"],
            "angles",
            seq(f"rotate-{a}" for a in (90, 180, 270)),
            "padding",
            seq(f"pad-{b}" for b in range(1, 9)),
        )
        print(
            "both, alignment, stream, neither",
            *[
                seq(f"{a}-{s}" for s in (3, 4, 5, 8))
                for a in ("both", "alignment", "stream", "neither")
            ],
        )
        for bg in ("block", "lines", "outline"):
            print(
                bg,
                *[
                    seq(f"{bg}-{ink}-{m}" for m in range(8))
                    for ink in ("color", "black")
                ],
            )
    for stage in ("before", "after"):
        print(
            stage,
            Counter(
                reads[f"{r['id']}-{stage}-clean.png"]
                for r in changed
                if r["condition"] == "clean" and r["stage"] == stage
            ),
            Counter(
                reads[f"{r['id']}-{stage}-{r['condition']}.png"]
                for r in changed
                if r["condition"] != "clean" and r["stage"] == stage
            ),
        )
