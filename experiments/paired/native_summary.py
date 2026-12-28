import csv, sys
from collections import Counter

with open(sys.argv[1]) as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 3000 and len(set(r["file"] for r in rows)) == 3000
for arm in "INM":
    print(
        arm,
        Counter(r["status"] for r in rows if r["file"].endswith("-" + arm + ".png")),
    )
for arm in "NM":
    by = {r["file"]: r["status"] == "1" for r in rows}
    print(
        "I vs " + arm,
        Counter((by[f"{i}-I.png"], by[f"{i}-{arm}.png"]) for i in range(1000)),
    )
