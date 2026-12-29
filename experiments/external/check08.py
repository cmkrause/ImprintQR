"""Run from the repo root with PYTHONPATH=python/src. Keep the case file private."""
from regression import rows, key, root, csv, sys, core, hashlib, ProcessPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
from time import perf_counter
import json
import subprocess

def check(case):
    opts = case["options"]
    start = perf_counter()
    cap = opts.get("maxVersion", 0)
    q = core.generate(opts["data"], opts["imprint"], colors=opts["colors"],
                      background=opts["background"], max_version=cap or 40)
    ms = (perf_counter()-start)*1000
    d = q.diagnostics
    assert d.minimum_reserve >= 1 and d.encoding_recovered == bool(cap)
    if cap:
        with TemporaryDirectory() as tmp:
            for ext in ("png", "svg"):
                file = Path(tmp) / ("case."+ext)
                q.save(file)
                other = core.load(file)
                assert other.data == q.data and other.matrix == q.matrix
    digest = hashlib.sha256(core._render(q.matrix, 1, 4).tobytes()).hexdigest()
    return [case["id"], case["art"], cap, digest, q.version, q.error_correction,
            q.mask, d.minimum_reserve, d.alignment_changes, round(ms,2)]

if __name__ == "__main__":
    assert __debug__
    urls = {i:s for i,src,s in csv.reader(open(sys.argv[1]))}
    assert len(urls)==188 and all(hashlib.sha256(s.encode()).hexdigest()[:16]==i for i,s in urls.items())
    base = {key(r):r for r in rows("trial") if r["name"]=="base"}
    cases = []
    for record in csv.DictReader(open(root/"baseline.csv")):
        r = base[key(record)]
        for cap in [0] + ([int(record["test_max_version"])] if record["test_max_version"] else []):
            opts = dict(data=urls[r["id"]], imprint=r["label"].split("|"), colors=r["color"], background=r["style"])
            if cap:
                opts["maxVersion"] = cap
            cases.append(dict(options=opts,id=r["id"],art=r["art"],expected=None if cap else record["rgb_sha256"]))
    assert len(cases)==404
    cases.sort(key=lambda c:"maxVersion" not in c["options"])
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"cases.json"
        path.write_text(json.dumps(cases))
        jobs = [subprocess.Popen(["node",root/"check08.mjs",path,str(i),"4"],stdout=subprocess.PIPE,text=True) for i in range(4)]
        with ProcessPoolExecutor(4) as pool:
            py = list(pool.map(check,cases))
        js = []
        for job in jobs:
            js.extend(csv.reader(job.stdout))
            assert job.wait()==0
    assert sorted([list(map(str,r[:-1])) for r in py])==sorted([r[:-1] for r in js])
    print("404 matching designs including 28 PNG and SVG round trips per library")
