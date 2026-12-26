import csv
from statistics import median
from pathlib import Path

rows=list(csv.DictReader(Path(__file__).with_name("results.csv").open()))
assert len(rows)==108
for mode in ["all","box","boxes","outline"]:
    group=[r for r in rows if mode=="all" or r["mode"]==mode]
    print(mode,len(group),"mask changes",sum(r["fastMask"]!=r["rankedMask"] for r in group))
    for name in ["fastScans","rankedScans"]:
        print(name,"clean",sum(int(r[name][0]) for r in group),
              "degraded",sum(r[name][1:].count("1") for r in group),"/",6*len(group))
    delta=[r["rankedScans"][1:].count("1")-r["fastScans"][1:].count("1") for r in group]
    print("better/equal/worse",sum(d>0 for d in delta),delta.count(0),sum(d<0 for d in delta))
    print("median fast/total/extra",*[median(int(r[k]) for r in group) for k in ("fastMs","totalMs")],
          median(int(r["totalMs"])-int(r["fastMs"]) for r in group))
