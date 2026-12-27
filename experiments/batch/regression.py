"""Compare released-source generation with retained 3E.5e ranked selections."""

from pathlib import Path
import csv, sys, subprocess, json, random, ast
from imprintqr import generate

src = Path("experiments/centered/study.py").read_text()
exec(
    ast.get_source_segment(
        src,
        next(n for n in ast.parse(src).body if getattr(n, "name", None) == "fixture"),
    )
)
script = """
import {generate} from 'imprintqr';
import {createInterface} from 'node:readline';
for await(const line of createInterface({input:process.stdin})){
 const q=await generate(JSON.parse(line));
 console.log(JSON.stringify([q.version,q.errorCorrection,q.mask,Buffer.from(q.pixels).toString('base64')]));
}
"""
import base64

with subprocess.Popen(
    ["node", "--input-type=module", "-e", script],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
) as node, open("experiments/packages/py.csv") as f:
    count = 0
    for r in csv.DictReader(f):
        if r["profile"] != "resilient" or r["repeat"] != "0":
            continue
        case = fixture(int(r["id"]))[0]
        print(json.dumps(case), file=node.stdin, flush=True)
        q = generate(**case)
        version, level, mask, pixels = json.loads(node.stdout.readline())
        assert (
            (version, level, mask)
            == (q.version, q.error_correction, q.mask)
            == (int(r["version"]), r["ec"], int(r["mask"]))
        ), r
        assert base64.b64decode(pixels) == bytes(
            k for row in q.matrix for rgb in row for k in (*rgb, 255)
        )
        count += 1
    node.stdin.close()
    assert count == 36 and node.wait() == 0
print("All 36 ranked selections and cross-language grids passed")
