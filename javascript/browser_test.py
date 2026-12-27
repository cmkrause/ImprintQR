"""Run from the project root after npm run build with Playwright Chromium."""
import base64
import io
import os
import subprocess

from PIL import Image
from playwright.sync_api import sync_playwright
import zxingcpp

reference = subprocess.check_output([
    "node_modules/.bin/esbuild", "node_modules/qrcode/lib/browser.js",
    "--bundle", "--global-name=Reference"
], text=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
    page = browser.new_page()
    page.add_script_tag(content=reference)
    page.add_script_tag(path="javascript/dist/imprintqr.min.js")
    page.route("http://test.local/index.js", lambda route: route.fulfill(
        path="javascript/dist/index.js", content_type="text/javascript",
        headers={"Access-Control-Allow-Origin": "*"}))
    images = page.evaluate("""async () => {
      const {default: QR, toCanvas, toDataURL} = await import("http://test.local/index.js");
      const data = "https://example.com";
      const plain = {width:231, margin:2, errorCorrectionLevel:"H", maskPattern:3};
      const canvas = document.createElement("canvas");
      const expected = await Reference.toDataURL(data, plain);
      if (await QR.toCanvas(canvas,data,plain) !== canvas ||
          canvas.toDataURL() !== expected || await toDataURL(data,plain) !== expected)
        throw Error("Ordinary output differs");
      const opts = {imprint:"MENU", colors:"#0054a4", background:"outline",
                    profile:"fast", scale:8, margin:5};
      if (await toCanvas(canvas,data,opts) !== canvas ||
          canvas.style.width !== canvas.width + "px") throw Error("Canvas reuse");
      const png = canvas.toDataURL();
      const other = await ImprintQR.toDataURL(data,opts);
      if (png !== other || await QR.toDataURL(canvas,data,opts) !== png ||
          (await QR.toCanvas(data,opts)).toDataURL() !== png) throw Error("PNG mismatch");
      for (const invalid of [{version:3},{maskPattern:1},{errorCorrectionLevel:"Q"},
                             {width:120},{margin:2},{scale:0}]) {
        let failed = false;
        try { await QR.toCanvas(data,{...opts,...invalid}); } catch { failed = true; }
        if (!failed) throw Error("Ignored " + JSON.stringify(invalid));
      }
      return [expected,png];
    }""")
    for uri in images:
        image = Image.open(io.BytesIO(base64.b64decode(uri.split(",")[1])))
        assert zxingcpp.read_barcode(image).text == "https://example.com"
    browser.close()
    print("Browser compatibility checks passed")
