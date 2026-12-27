"""Run with PYTHONPATH=build/base after starting font-bench.mjs."""
from imprintqr import core
from pathlib import Path
from PIL import Image
import json, time, base64, csv, shutil
versions=["2.003","3.003"]
fonts=[]
for v in versions:
    shutil.copy("build/"+v+".bdf","build/base/imprintqr/Tiny5.bdf")
    core._load_tiny5_bdf.cache_clear()
    fonts.append(core._load_tiny5_bdf())
cases=json.loads(Path("build/font-cases.json").read_text())
rows=[]
def record(engine,q,image):
    n=17+4*q[0]
    ok=core._decodes_exactly(image,c["data"])
    count=sum(core._decodes_exactly(core._degraded_sample(image,n,*p),c["data"]) for p in core._RESILIENCE_PROFILES)
    rows.append([engine,versions[j],i,"|".join(c["imprint"]),c["background"],*q,int(ok),count])
for i,c in enumerate(cases):
    for j in [i%2,1-i%2]:
        core._load_tiny5_bdf=lambda:fonts[j]
        start=time.perf_counter()
        q=core.generate(**c)
        ms=round(1000*(time.perf_counter()-start))
        record("python",[q.version,q.error_correction,q.mask,ms],q.image)
for i,c in enumerate(cases):
    for j in [0,1]:
        path=Path(f"build/js-{i}-{j}.json")
        for _ in range(120):
            if path.exists():break
            time.sleep(1)
        *q,rgba=json.loads(path.read_text())
        n=17+4*q[0]
        im=Image.frombytes("RGBA",(n,n),base64.b64decode(rgba)).convert("RGB")
        image=Image.new("RGB",((n+8)*16,)*2,"white")
        image.paste(im.resize((n*16,n*16),Image.Resampling.NEAREST),(64,64))
        record("js",q,image)
with open("experiments/font-results.csv","w") as out:
    w=csv.writer(out,lineterminator="\n")
    w.writerow("engine font id label background version ec mask ms clean degradedOf6".split())
    w.writerows(rows)
