"""Compare only changed Studio outputs using the original 4H readers."""

import csv
from ablation import records, case, root
import panel
from extra import check

with (root / "changed.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "stage", "condition", "reads"])
    for i, tag, im in records():
        stage, condition = tag.split("-")
        if stage not in ("before", "after"):
            continue
        data = case(i)[1]
        seq = panel.read(im, data) + check(im, data)
        assert len(seq) == 12
        w.writerow([i, stage, condition, seq])
