"""Log compact per-case results in the same order as the input manifest."""
import sys
import csv
from collections import defaultdict

data = defaultdict(dict)
with open(sys.argv[1]) as f:
    for r in csv.DictReader(f):
        i, arm, tag = r['file'][:-4].split('-')
        assert r['status'] in ('1','0','X') and (arm,tag) not in data[i]
        data[i][arm,tag] = r['status']
assert len(data)==250
for i, reads in data.items():
    assert len(reads) in (4,12)
    print('SDKROW',i,''.join(reads.get((a,t),'-') for a in 'INM' for t in ('up','half','144','192')))
