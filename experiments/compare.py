"""Run from repository root after building the probe bundles."""
import json
import os
from pathlib import Path
from statistics import median
import segno
from playwright.sync_api import sync_playwright
from imprintqr import core

cases = json.loads(Path("test-vectors/cases.json").read_text())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
    page = browser.new_page()
    for script in ["build/probe.js", "build/decoders.js", "experiments/probe.js"]:
        page.add_script_tag(path=script)
    print(browser.version)
    for c, versions in zip(cases, [[3,4],[6],[5,6]], strict=True):
        url = c["data"]
        overlay = core._make_text_overlay(
            [core._text_bitmap(t) for t in c["imprint"]],
            core._normalize_colors(c["colors"], len(c["imprint"])), {"block":"box","lines":"boxes","outline":"outline"}[c["background"]])
        rows = page.evaluate("args=>probe(...args)", [c, versions])
        for v in versions:
            masks = [[] for _ in range(8)]
            for r in rows:
                if r["version"] != v:
                    continue
                m = r["mask"]
                qr = segno.make_qr(url, version=v, error="H", mask=m, boost_error=False)
                assert list(map(bool,overlay.white_area.tobytes())) == r["overlay"]
                assert list(map(bool,overlay.foreground.tobytes())) == r["ink"]
                if m == 0:
                    print("raw differences",sum(a!=b for a,b in zip(b"".join(qr.matrix),r["raw"])))
                matrix = core._candidate_matrix(qr, overlay)
                from types import SimpleNamespace
                n = len(matrix)
                raw = r["raw"]
                other = core._candidate_matrix(SimpleNamespace(matrix=[raw[i:i+n] for i in range(0,len(raw),n)]),overlay)
                assert [b for row in other for rgb in row for b in (*rgb,255)] == r["pixels"]
                rgba = [b for row in matrix for rgb in row for b in (*rgb,255)]
                js = page.evaluate("""([rgba,n,url])=>[4,16].map(scale=>{
                    const img=engine.decoderImage(rgba,n,scale);
                    return jsQR(img.data,img.width,img.height,{inversionAttempts:'dontInvert'})?.data===url;
                })""",[rgba,n,url])
                def zx(mat):
                    return [core._decodes_exactly(core._render(mat, scale=s),url) for s in (4,16)]
                checks = r["pass"] + zx(other) + js + zx(matrix)
                for passed, accepted in zip(checks,masks):
                    if passed:
                        accepted.append(m)
            print(c["background"],v,masks,flush=True)
        times = [[],[]]
        winners = [set(),set()]
        for i in range(8):
            for rank in (i%2,1-i%2):
                ms,mask,score,*_ = page.evaluate("args=>benchmark(...args)",[c,core._RESILIENCE_PROFILES,rank])
                if i:
                    times[rank].append(ms)
                    winners[rank].add((mask,score))
        print("median ms",list(map(median,times)),winners,flush=True)
    browser.close()
