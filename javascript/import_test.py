"""Check both importers against the same modified images and Studio UI."""

import base64
import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from PIL.PngImagePlugin import PngInfo
from playwright.sync_api import sync_playwright
import imprintqr as qr

with TemporaryDirectory() as directory:
    root = Path(directory)
    q = qr.generate("https://actual.example", "QR")
    svg = q.to_svg()
    saved = re.search(r'<metadata id="imprintqr">(.+?)</metadata>', svg)[1]
    settings = json.loads(base64.b64decode(saved))
    assert settings["formatVersion"] == 2 and settings["algorithmVersion"] == "0.6"
    assert "profile" not in settings
    for revision in (1, 3):
        previous = dict(settings, formatVersion=revision, algorithmVersion="0.5", profile="fast")
        encoded = base64.b64encode(json.dumps(previous).encode()).decode()
        file = root / f"revision{revision}.svg"
        file.write_text(svg.replace(saved, encoded))
        if revision == 1:
            restored = qr.load(file)
            assert restored.data == q.data and restored.algorithm_version == "0.6"
            assert not hasattr(restored, "profile")
        else:
            try:
                qr.load(file)
            except qr.InvalidOptionError:
                pass
            else:
                raise AssertionError("Unknown revision accepted")
    settings["data"] = "https://stored.example"
    text = json.dumps(settings)
    info = PngInfo()
    info.add_itxt("ImprintQR", text)
    q.image.save(root / "different.png", pnginfo=info)
    Image.new("RGB", q.image.size, "white").save(root / "blank.png", pnginfo=info)
    changed = svg.replace(saved, base64.b64encode(text.encode()).decode())
    (root / "different.svg").write_text(changed)
    (root / "blank.svg").write_text(re.sub("<path [^>]+/>", "", changed))
    (root / "extra.svg").write_text(changed.replace("</svg>", '<rect width="100%"/></svg>'))
    (root / "broken.png").write_bytes(q.to_png()[:-6])
    for ext in ("svg", "png"):
        for allow in (True, False):
            try:
                qr.load(root / f"different.{ext}", allow_unverified=allow)
            except qr.DestinationMismatchError as e:
                assert (e.decoded, e.stored) == (q.data, settings["data"])
            else:
                raise AssertionError("Mismatch accepted")
        try:
            qr.load(root / f"blank.{ext}")
        except qr.UnverifiedDesignError:
            pass
        else:
            raise AssertionError("Blank accepted")
        assert qr.load(root / f"blank.{ext}", allow_unverified=True).data == settings["data"]
    for filename in ("extra.svg", "broken.png"):
        try:
            qr.load(root / filename, allow_unverified=True)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid artwork accepted")
    subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            """
      import {load,DestinationMismatchError,UnverifiedDesignError} from "imprintqr";
      import assert from "node:assert/strict";
      import {readFileSync} from "node:fs";
      const open=(name,allowUnverified=false)=>load(readFileSync(process.argv[1]+"/"+name),{allowUnverified});
      const old=await open("revision1.svg");
      assert.equal(old.algorithmVersion,"0.6");
      assert.equal(old.data,"https://actual.example");
      assert(!("profile" in old));
      const next=JSON.parse(atob(old.toSVG().match(/<metadata id="imprintqr">([^<]+)/)[1]));
      assert.equal(next.formatVersion,2);
      assert(!("profile" in next));
      await assert.rejects(open("revision3.svg"));
      for(const ext of ["png","svg"]){
        for(const allow of [true,false]) await assert.rejects(open("different."+ext,allow),
          e=>e instanceof DestinationMismatchError && e.decoded==="https://actual.example" && e.stored==="https://stored.example");
        await assert.rejects(open("blank."+ext),UnverifiedDesignError);
        assert.equal((await open("blank."+ext,true)).data,"https://stored.example");
      }
      for(const file of ["extra.svg","broken.png"]) await assert.rejects(open(file,true));
    """,
            directory,
        ],
        check=True,
    )

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.set_default_timeout(10000)

        def serve(route):
            name = route.request.url.split("/")[-1] or "index.html"
            if name in ["index.html", "main.js", "main.css", "favicon.svg"]:
                route.fulfill(path="dist/" + name)
            else:
                route.abort()

        page.route("**/*", serve)
        page.goto("http://studio.local/")
        page.wait_for_selector("canvas")
        picker = page.locator("input[type=file]")
        picker.set_input_files(root / "different.svg")
        page.get_by_text("Import blocked.", exact=False).wait_for()
        assert page.locator("[role=alert] a").count() == 0
        assert page.get_by_text("Import unverified settings only").count() == 0
        assert page.input_value("#destination") != "https://stored.example"
        picker.set_input_files(root / "blank.png")
        page.get_by_text("Import unverified settings only").click()
        page.wait_for_selector("canvas")
        assert page.input_value("#destination") == "https://stored.example"
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        browser.close()
print("Mismatch, recovery, malformed imports and Studio checks passed")
