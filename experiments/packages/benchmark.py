import os
import base64, csv, random, sys, time
from pathlib import Path
import ast


def extract(path, name):
    src = Path(path).read_text()
    return ast.get_source_segment(
        src, next(n for n in ast.parse(src).body if getattr(n, "name", None) == name)
    )


from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
base = Path("build/package-study")
sys.path.insert(0, str((base / "installed").resolve()))
import imprintqr

exec(extract("experiments/centered/study.py", "fixture"))


def py(c, profile):
    t = time.perf_counter()
    q = imprintqr.generate(**c, profile=profile)
    a = time.perf_counter()
    png = q.to_png()
    b = time.perf_counter()
    svg = q.to_svg()
    end = time.perf_counter()
    return [
        q.version,
        q.error_correction,
        q.mask,
        q.diagnostics.weakest_margin,
        q.diagnostics.damaged_codewords,
        *[round(1000 * x, 2) for x in [a - t, b - a, end - b]],
        bytes(k for row in q.matrix for rgb in row for k in (*rgb, 255)),
        png,
        svg.encode(),
    ]


def browser(c, profile):
    r = page.evaluate(
        """async ([c,profile])=>{
 const t=performance.now(),q=await ImprintQR.generate({...c,profile}),a=performance.now(),png=await q.toPNG(),b=performance.now(),svg=q.toSVG(),end=performance.now();
 function enc(arr){let s="";for(let i=0;i<arr.length;i+=8192)s+=String.fromCharCode(...arr.subarray(i,i+8192));return btoa(s)}
 return [q.version,q.errorCorrection,q.mask,q.diagnostics.weakestMargin,q.diagnostics.damagedCodewords,a-t,b-a,end-b,enc(q.pixels),enc(png),enc(new TextEncoder().encode(svg))]
 }""",
        [c, profile],
    )
    return r[:5] + [round(x, 2) for x in r[5:8]] + [base64.b64decode(x) for x in r[8:]]


def bench(fn):
    with (root / (fn.__name__ + ".csv")).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "id profile repeat version ec mask reserve words generate png svg".split()
        )
        fn(fixture(0)[0], "fast")
        for repeat in range(2):
            for i in range(36):
                for mode in (
                    ["fast", "resilient"] if (i + repeat) % 2 else ["resilient", "fast"]
                ):
                    r = fn(fixture(i)[0], mode)
                    w.writerow([i, mode, repeat, *r[:8]])
                    f.flush()
                    for ext, data in zip(["rgba", "png", "svg"], r[8:]):
                        path = base / f"{fn.__name__}-{i}-{mode}.{ext}"
                        if repeat == 0:
                            path.write_bytes(data)
                        elif ext == "rgba":
                            assert path.read_bytes() == data


if __name__ == "__main__":
    with sync_playwright() as p:
        app = p.chromium.launch(
            executable_path=os.environ.get("CHROME"), args=["--no-sandbox"]
        )
        print(app.version, flush=True)
        page = app.new_page()
        page.add_script_tag(path=str(base / "package/dist/imprintqr.min.js"))
        bench(browser)
        app.close()
    if "--browser-only" not in sys.argv:
        bench(py)
