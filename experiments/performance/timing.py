"""Run from the optimized repository root. See README for reference builds."""

import csv, json, os, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).parent
build = sys.argv[1]
dest = Path("build/perf") / build if build not in ("after", "worker") else Path(".")
sys.path.insert(0, str(dest.resolve() / "python/src"))
from imprintqr import generate

cases = list(
    map(
        json.loads,
        (root.parent / "resilience/development.jsonl").read_text().splitlines(),
    )
)
ids = [0, 78, 109, 127, 38, 170, 51, 165, 28, 112, 89, 215]


def inputs(i, profile):
    return {k: cases[i][k] for k in ["data", "imprint", "colors", "background"]} | {
        "profile": profile
    }


def python(c):
    start = time.perf_counter()
    q = generate(**c)
    return [
        (time.perf_counter() - start) * 1000,
        0,
        q.version,
        q.error_correction,
        q.mask,
        q.attempts,
    ]


js = """async c=>{
 const now=()=>performance.now();
 const pause=()=>new Promise(r=>setTimeout(r,6));
 let last=now(),gap=0;
 const timer=setInterval(()=>{const t=now();gap=Math.max(gap,t-last);last=t},4);
 await pause();
 const t=last=now();gap=0;
 const q=await ImprintQR.generate(c);
 const elapsed=now()-t;
 await pause();clearInterval(timer);
 return [elapsed,gap,q.version,q.errorCorrection,q.mask,q.attempts];
}"""
with sync_playwright() as p, (root / (build + ".csv")).open("w") as f:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME"))
    page = browser.new_page()
    bundle = dest / "javascript/dist/imprintqr.min.js"
    if build == "worker":
        page.evaluate(
            """bundle=>{
     const script=bundle+"\\n"+`onmessage=async ({data})=>{
      try {
       const q=await ImprintQR.generate(data);
       const pixels=q.pixels;
       postMessage({version:q.version,errorCorrection:q.errorCorrection,mask:q.mask,attempts:q.attempts,pixels},[pixels.buffer]);
      } catch (error) {postMessage({error:String(error)})}
     }`;
     const url=URL.createObjectURL(new Blob([script],{type:'text/javascript'}));
     const worker=new Worker(url);
     window.ImprintQR={generate:args=>new Promise((resolve,reject)=>{
       worker.onmessage=({data})=>data.error?reject(Error(data.error)):resolve(data);
       worker.onerror=e=>reject(Error(e.message));
       worker.postMessage(args);
     })};
    }""",
            bundle.read_text(),
        )
    else:
        page.add_script_tag(path=str(bundle))
    writer = csv.writer(f, lineterminator="\n")
    writer.writerow(
        "runtime,round,id,profile,ms,gap,version,ec,mask,attempts".split(",")
    )
    for engine, run in [
        ("python", python),
        ("browser", lambda c: page.evaluate(js, c)),
    ]:
        if build == "worker" and engine == "python":
            continue
        for profile in ["fast", "resilient"]:
            run(inputs(7, profile))
        for rep in range(3):
            for j, i in enumerate(ids):
                for profile in (
                    ["fast", "resilient"] if (rep + j) % 2 else ["resilient", "fast"]
                ):
                    elapsed, gap, *rest = run(inputs(i, profile))
                    writer.writerow(
                        [
                            engine,
                            rep,
                            i,
                            profile,
                            round(elapsed, 2),
                            round(gap, 2),
                            *rest,
                        ]
                    )
                    f.flush()
    browser.close()
