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
    assert settings["formatVersion"] == 1 and settings["algorithmVersion"] == "0.8"
    assert "profile" not in settings
    unsupported = dict(settings, formatVersion=2)
    encoded = base64.b64encode(json.dumps(unsupported).encode()).decode()
    (root / "unsupported.svg").write_text(svg.replace(saved, encoded))
    info = PngInfo()
    info.add_itxt("ImprintQR", json.dumps(unsupported))
    q.image.save(root / "unsupported.png", pnginfo=info)
    for ext in ("png", "svg"):
        for allow in (False, True):
            try:
                qr.load(root / f"unsupported.{ext}", allow_unverified=allow)
            except qr.InvalidOptionError as error:
                assert "version 1" in str(error)
            else:
                raise AssertionError("Unsupported design format accepted")
    for name, invalid in [
        ("extra-field", dict(settings, unexpected=True)),
        ("missing-field", {k: v for k, v in settings.items() if k != "algorithmVersion"}),
    ]:
        encoded = base64.b64encode(json.dumps(invalid).encode()).decode()
        file = root / f"{name}.svg"
        file.write_text(svg.replace(saved, encoded))
        try:
            qr.load(file)
        except qr.InvalidOptionError as error:
            assert "settings" in str(error)
        else:
            raise AssertionError("Invalid settings accepted")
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
      for(const file of ["extra-field.svg","missing-field.svg"])
        await assert.rejects(open(file), /settings/);
      for(const ext of ["png","svg"]){
        for(const allow of [true,false])
          await assert.rejects(open("unsupported."+ext,allow), /version 1/);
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
            name = route.request.url.split("?", 1)[0].split("/")[-1] or "index.html"
            if name in {"index.html", "main.js", "worker.js", "main.css", "favicon.svg", "logo.svg",
                        "examples.html", "guide.html", "developers.html", "about.html"} or re.fullmatch(
                r"example-[a-z-]+\.svg", name
            ):
                route.fulfill(path="dist/" + name)
            else:
                route.abort()

        # Hold a real worker response until the editor has been changed.
        page.add_init_script("""
          window.workerCount = 0;
          window.Worker = class extends Worker {
            constructor(...args) {
              super(...args);
              window.workerCount++;
              this.addEventListener('message', event => {
                if (event.data.preview?.data === "outdated") {
                  event.stopImmediatePropagation();
                  const receive = this.onmessage;
                  window.deliverOld = () => receive.call(this, event);
                }
              });
            }
          };
        """)
        page.route("**/*", serve)
        page.goto("http://studio.local/ImprintQR/")
        page.wait_for_selector("canvas")
        assert page.locator("dl").count() == 0
        page.get_by_label("Settings", exact=True).click()
        page.get_by_text("Show technical details", exact=True).click()
        page.keyboard.press("Escape")
        page.reload()
        page.get_by_text("QR version", exact=True).wait_for()
        page.get_by_text("Encoding recovery", exact=True).wait_for()
        page.get_by_text(re.compile(r"For screens, start at [0-9]+ px wide")).wait_for()
        page.get_by_label("Move line 1 down").click()
        page.wait_for_function('document.activeElement.getAttribute("aria-label") === "Line 2"')
        assert page.get_by_label("Line 1", exact=True).input_value() == "ME"
        page.get_by_text("Add line", exact=True).click()
        page.get_by_label("Remove line 3").click()
        page.get_by_label("Hex color for line 1").fill("#00")
        page.locator("#color-hint").wait_for()
        page.get_by_label("Hex color for line 1").fill("#002255")
        page.fill("#destination", "outdated")
        page.wait_for_function("typeof window.deliverOld === 'function'")
        assert page.evaluate("window.workerCount") == 1
        page.fill("#destination", "")
        page.evaluate("window.deliverOld()")
        assert not page.locator("canvas").count()
        assert not page.get_by_text("Download PNG", exact=True).count()
        for destination in ["new", "newer", "https://latest.example"]:
            page.fill("#destination", destination)
        page.wait_for_selector("canvas")
        page.get_by_text("View preview", exact=True).click()
        assert page.locator("canvas").bounding_box()["y"] < 844
        filename = page.get_by_label("File name", exact=True)
        assert filename.get_attribute("placeholder") == "ME-SCAN"
        filename.fill("Class / Week 1.svg")
        for fmt in ("PNG", "SVG"):
            with page.expect_download() as download:
                page.get_by_text("Download " + fmt, exact=True).click()
            assert download.value.suggested_filename == "Class-Week-1." + fmt.lower()
            saved_path = root / ("latest." + fmt.lower())
            download.value.save_as(saved_path)
            assert qr.load(saved_path).data == destination
        page.get_by_text("Show lettering", exact=True).click()
        page.fill("#destination", "First line\nSecond line")
        page.wait_for_selector("canvas")
        picker = page.locator("input[type=file]")
        picker.set_input_files(root / "different.svg")
        page.get_by_text("Cancel", exact=True).click()
        assert page.input_value("#destination") == "First line\nSecond line"
        picker.set_input_files(root / "different.svg")
        page.get_by_text("Open file", exact=True).click()
        page.get_by_text("Import blocked.", exact=False).wait_for()
        assert page.locator("[role=alert] a").count() == 0
        assert page.get_by_text("Import unverified settings only").count() == 0
        assert page.input_value("#destination") != "https://stored.example"
        with page.expect_download() as prior:
            page.get_by_text("Download SVG", exact=True).click()
        prior.value.save_as(root / "prior.svg")
        assert qr.load(root / "prior.svg").data == "First line\nSecond line"
        picker.set_input_files(root / "blank.png")
        page.get_by_text("Open file", exact=True).click()
        page.get_by_text("Import unverified settings only").click()
        page.wait_for_function("""document.querySelector("#destination").value === "https://stored.example" """)
        assert page.input_value("#destination") == "https://stored.example"
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        # Defaults never overwrite an open design.
        page.get_by_label("Settings", exact=True).click()
        panel = page.locator("dialog")
        panel.get_by_label("Text background").select_option("lines")
        panel.get_by_label("Default hex color").fill("#123456")
        panel.get_by_label("Export size").select_option("8")
        panel.get_by_label("Editable files by default").uncheck()
        assert panel.evaluate("e => e.scrollWidth <= e.clientWidth")
        panel.get_by_text("Done").click()
        size = page.get_by_label("Current export size")
        editable = page.get_by_label("Editable file", exact=True)
        assert size.input_value() == "16" and editable.is_checked()
        page.reload()
        page.wait_for_selector("canvas")
        assert size.input_value() == "8" and not editable.is_checked()
        assert page.locator('input[name=mode]:checked').input_value() == "lines"
        assert page.get_by_label("Hex color for line 1").input_value() == "#123456"
        size.select_option("24")
        page.wait_for_selector("canvas")
        assert size.input_value() == "24"
        with page.expect_download() as export:
            page.get_by_text("Download PNG", exact=True).click()
        with Image.open(export.value.path()) as image:
            assert "ImprintQR" not in image.info
            assert image.width == page.locator("canvas").evaluate("c => c.width")
        picker.set_input_files({
            "name":"flat.png", "mimeType":"image/png", "buffer":export.value.path().read_bytes()
        })
        page.get_by_text("Open file", exact=True).click()
        page.get_by_text("No editable settings found.", exact=False).wait_for()
        assert size.input_value() == "24"
        page.evaluate("""svg => {
          const dataTransfer = new DataTransfer();
          dataTransfer.items.add(new File([svg], "latest.svg", {type:"image/svg+xml"}));
          window.dispatchEvent(new DragEvent("drop",{dataTransfer}));
        }""", (root / "latest.svg").read_text())
        page.get_by_text("Open file", exact=True).click()
        page.wait_for_function('document.querySelector(".file-name input")?.value === "latest"')
        page.wait_for_selector("canvas")
        assert size.input_value() == "16"
        assert page.get_by_label("Hex color for line 1").input_value() == "#002255"
        assert page.locator('input[name=mode]:checked').input_value() == "outline"
        page.get_by_label("New design", exact=True).click()
        page.get_by_text("Start new design", exact=True).click()
        assert page.get_by_label("Hex color for line 1").input_value() == "#123456"
        page.fill("#destination", "Test")
        page.get_by_label("Line 1", exact=True).fill("QR")
        page.wait_for_selector("canvas")
        assert size.input_value() == "8"
        page.get_by_label("Settings", exact=True).click()
        panel.get_by_text("Restore defaults").click()
        page.reload()
        page.wait_for_selector("canvas")
        assert size.input_value() == "16" and editable.is_checked()
        assert page.locator("dl").count() == 0
        assert page.get_by_label("Hex color for line 1").input_value() == "#202020"
        assert page.locator('input[name=mode]:checked').input_value() == "outline"
        for slug in ["guide", "developers", "about", "examples"]:
            page.goto(f"http://studio.local/ImprintQR/{slug}.html")
            assert page.evaluate("document.documentElement.scrollWidth") <= 390
            assert page.locator('nav [aria-current="page"]').inner_text().lower() == slug
        page.get_by_label("Close-up").check()
        for mode in ("block", "outline", "lines"):
            page.get_by_role("radio", name=mode.title()).check()
            visible = page.locator(".variant:visible")
            assert visible.count() == 6
            for card in visible.all():
                assert card.get_attribute("data-mode") == mode
                assert card.locator("img").get_attribute("src") == card.locator("[download]").get_attribute("href")
                assert card.locator(".button").get_attribute("href").endswith("background=" + mode)
        page.locator("article").filter(has_text="Class check-in").locator(".variant:visible .button").click()
        page.wait_for_selector("canvas")
        assert page.input_value("#destination") == "https://example.com/check-in"
        assert page.get_by_label("Line 1", exact=True).input_value() == "CHECK"
        assert page.get_by_label("Line 2", exact=True).input_value() == "IN"
        assert page.locator('input[name=mode]:checked').input_value() == "lines"
        browser.close()
print("Mismatch, recovery, malformed imports and Studio checks passed")
