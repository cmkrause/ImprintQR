"""Run after npm run build and installation of the Python package."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import imprintqr as qr
from PIL import Image
import zxingcpp

with TemporaryDirectory() as directory:
    root = Path(directory)
    original = qr.generate(
        "https://example.com/café/東京",
        qr.TextImprint(["HELLO", "WORLD"], ["#0054a4", [245, 130, 32]], "lines"),
        min_version=5,
        max_version=12,
        min_error_correction="Q",
    )
    for ext in ["png", "svg"]:
        original.save(root / f"py.{ext}", scale=9, border=5)
        original.save(root / f"plain.{ext}", metadata=False)
    subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            """
      import {load,generate} from 'imprintqr';
      import assert from 'node:assert/strict';
      import {readFileSync,writeFileSync} from 'node:fs';
      const dir=process.argv[1]+"/";
      for (const ext of ["png","svg"]) {
        await assert.rejects(load(readFileSync(dir+"plain."+ext)));
        const q=await load(readFileSync(dir+"py."+ext));
        assert.equal(q.data,"https://example.com/café/東京");
        assert.deepEqual(q.imprint.colors,["#0054a4","#f58220"]);
        assert.equal(q.imprint.background,"lines");
        assert.deepEqual([q.scale,q.border,q.minVersion,q.maxVersion,q.minErrorCorrection],[9,5,5,12,"Q"]);
        const changed=await q.regenerate({data:"https://example.org/2"});
        const exportImage=opts=>ext==="png"?changed.toPNG(opts):changed.toSVG(opts);
        writeFileSync(dir+"js."+ext,await exportImage({}));
        writeFileSync(dir+"flat."+ext,await exportImage({metadata:false}));
      }
      const ordinary=await generate({data:"test"});
      assert.equal(ordinary.imprint,null);
      await assert.rejects(generate({data:"test",maxVersion:0}));
      await assert.rejects(generate({data:"test",imprint:{type:"text",text:"A"},colors:"#000"}));
    """,
            directory,
        ],
        check=True,
    )
    for ext in ["png", "svg"]:
        restored = qr.load(root / f"js.{ext}")
        assert restored.imprint == original.imprint
        assert restored.data == "https://example.org/2"
        assert (restored.scale, restored.border) == (9, 5)
        assert restored.regenerate(data="https://example.org/3").imprint == original.imprint
        try:
            qr.load(root / f"flat.{ext}")
        except ValueError:
            pass
        else:
            raise AssertionError("Opt-out failed")
    for name, data in [("py", original.data), ("js", restored.data)]:
        with Image.open(root / f"{name}.png") as image:
            assert zxingcpp.read_barcode(image).text == data
    print("Cross-language design checks passed")

# The published gallery doubles as an interoperability fixture.
for example in json.loads(Path("website/examples.json").read_text(encoding="utf8")):
    for mode in ("block", "lines", "outline"):
        restored = qr.load(Path("dist") / f"example-{example['id']}-{mode}.svg")
        assert restored.data == example["data"]
        assert restored.imprint == qr.TextImprint(example["imprint"], example["colors"], mode)
print("All gallery designs and backgrounds verified in Python")
