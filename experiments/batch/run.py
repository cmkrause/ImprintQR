"""Sequential warm batch. A new synthetic attendance link for each export."""

import csv, os, random, time, base64
from pathlib import Path
from playwright.sync_api import sync_playwright
from imprintqr import generate
from PIL import Image
from io import BytesIO
import zxingcpp

root = Path(__file__).resolve().parent


def case(i):
    rng = random.Random(6800 + i)
    token = "".join(
        rng.choices(
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=84
        )
    )
    return dict(
        data=f"https://attendance.example.org/form?session={i}&id={token}",
        imprint=["GEOG", "001"] if i % 2 else "001",
        background="lines",
    )


def python(c):
    start = time.perf_counter()
    q = generate(**c)
    mid = time.perf_counter()
    png = q.to_png()
    end = time.perf_counter()
    return (
        q.version,
        q.error_correction,
        q.mask,
        (mid - start) * 1000,
        (end - mid) * 1000,
        png,
    )


def browser(c):
    *info, png = page.evaluate(
        """async c=>{
      const start=performance.now(),q=await ImprintQR.generate(c),mid=performance.now(),bytes=await q.toPNG(),end=performance.now();
      let s="";for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));
      return [q.version,q.errorCorrection,q.mask,mid-start,end-mid,btoa(s)]
    }""",
        c,
    )
    return *info, base64.b64decode(png)


def bench(fn):
    fn(case(201))
    with (root / (fn.__name__ + ".csv")).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "version", "ec", "mask", "generate_ms", "png_ms"])
        for i in range(200):
            c = case(i)
            v, ec, m, g, p, png = fn(c)
            q = zxingcpp.read_barcode(
                Image.open(BytesIO(png)), text_mode=zxingcpp.TextMode.Plain
            )
            assert q and q.bytes == c["data"].encode() and q.text == c["data"]
            w.writerow([i, v, ec, m, round(g, 2), round(p, 2)])
            f.flush()


bench(python)
with sync_playwright() as pw:
    app = pw.chromium.launch(executable_path=os.getenv("CHROME"))
    page = app.new_page()
    page.add_script_tag(path="javascript/dist/imprintqr.min.js")
    bench(browser)
    app.close()
