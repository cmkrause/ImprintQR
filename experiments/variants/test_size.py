import json, subprocess
from pathlib import Path
from size import sizing

cases = []
for v in range(1, 41):
    for b in [4, 5, 8, 12]:
        n = 17 + 4 * v + 2 * b
        for w in [None, 3 * n - 1, 3 * n, 4 * n - 1, 4 * n, 4 * n + 1]:
            cases.append([v, b, w, None])
        cases.append([v, b, 4 * n, 3 * n])
cases.extend(
    [[0, 4], [41, 4], [8, 3], [1, 4, 0], [7, 4, None, 2], [True, 4], [8, 4, 12.5]]
)


def check(t):
    try:
        return sizing(*t)
    except ValueError:
        return None


js = """import {sizing} from './size.mjs'; import fs from 'node:fs';
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(t=>{try{return sizing(...t)}catch{return null}})))"""
assert list(map(check, cases)) == json.loads(
    subprocess.check_output(
        ["node", "--input-type=module", "-e", js],
        cwd=Path(__file__).parent,
        input=json.dumps(cases).encode(),
    )
)
assert sizing(8, 6, 244)["target"] == 244 and sizing(7, 4, 212, 159)["band"] == "under4"
print(len(cases), "geometry checks passed")
