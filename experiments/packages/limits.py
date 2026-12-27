from benchmark import base, fixture, imprintqr, sync_playwright, base64
import os
from qrcode import base as blocks, constants

with sync_playwright() as p:
    app = p.chromium.launch(executable_path=os.getenv("CHROME"), args=["--no-sandbox"])
    page = app.new_page()
    page.add_script_tag(path=str(base / "package/dist/imprintqr.min.js"))
    for v in [1, 9, 10, 26, 27, 40]:
        for ec in "LMQH":
            limit = sum(
                b.data_count
                for b in blocks.rs_blocks(v, getattr(constants, "ERROR_CORRECT_" + ec))
            ) - (3 if v < 10 else 4)
            for extra in [0, 1]:
                d = "é" + "x" * (limit - 2 + extra)
                try:
                    q = imprintqr.generate(
                        d,
                        min_version=v,
                        max_version=v,
                        min_error_correction=ec,
                        scale=4,
                    )
                    result = bytes(
                        k for row in q.matrix for rgb in row for k in (*rgb, 255)
                    )
                except imprintqr.CapacityError:
                    result = None
                browser = page.evaluate(
                    """async ([data,v,ec])=>{
             try{const q=await ImprintQR.generate({data,minVersion:v,maxVersion:v,minErrorCorrection:ec,scale:4});return btoa(Array.from(q.pixels,b=>String.fromCharCode(b)).join(""))}
             catch(e){if(e.code==='CAPACITY_EXCEEDED')return null;throw e}
            }""",
                    [d, v, ec],
                )
                assert (result is None) == bool(extra) and result == (
                    base64.b64decode(browser) if browser else None
                ), (v, ec, extra)
    print("24 capacity pairs passed", flush=True)
    for i in [0, 1, 15, 29, 35]:
        for profile in ["fast", "resilient"]:
            for fmt in ["svg", "png"]:
                q = imprintqr.load(base / f"browser-{i}-{profile}.{fmt}")
                assert q.data == fixture(i)[0]["data"] and q.profile == profile
                content = base64.b64encode(
                    (base / f"py-{i}-{profile}.{fmt}").read_bytes()
                ).decode()
                got = page.evaluate(
                    """async s=>{const q=await ImprintQR.load(Uint8Array.from(atob(s),c=>c.charCodeAt(0)));return [q.data,q.profile]}""",
                    content,
                )
                assert got == [q.data, profile]
    print("40 cross-loads passed")
    app.close()
