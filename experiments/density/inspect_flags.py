"""Reproduce only nonmatching single-reader results using the original inputs."""

from pathlib import Path
import csv, subprocess, base64, json, tempfile
from PIL import Image
import zxingcpp
import frames
from frames import root, case

js = """
import Reader from "qrcode-reader";
import { createInterface } from "node:readline";
const log=console.log;
console.log=()=>{};
for await (const line of createInterface({input:process.stdin})){
 const [width,encoded]=JSON.parse(line);
 const reader=new Reader();
 let result=null;
 reader.callback=(err,out)=>{if(!err) result=out?.result};
 reader.decode({width,height:width,data:new Uint8ClampedArray(Buffer.from(encoded,"base64"))});
 log(JSON.stringify(result));
}
"""
cases = {r["key"]: r for r in csv.DictReader((root / "cases.csv").open())}
flagged = [r for r in csv.DictReader((root / "panel.csv").open()) if "X" in r["reads"]]
with tempfile.TemporaryDirectory() as folder, subprocess.Popen(
    ["node", "--input-type=module", "-e", js],
    cwd="build/compat",
    text=True,
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
) as node, (root / "flags.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["file", "reader", "format", "expected", "returned_json"])
    for r in flagged:
        key, tag = r["file"][:-4].split("-")
        a = cases[key]
        i = int(a["id"])
        frames.tags = [tag]
        row, data = frames.write(
            (
                (i, a["group"], int(a["version"]) if a["group"] == "fixed" else 0),
                Path(folder),
            )
        )
        assert row[0] == key
        with Image.open(Path(folder) / r["file"]) as im:
            if r["reads"][0] == "X":
                hit = zxingcpp.read_barcode(im, text_mode=zxingcpp.TextMode.Plain)
                value = hit.text
                fmt = str(hit.format)
                reader = "ZXing-C++"
            else:
                assert r["reads"][10] == "X"
                print(
                    json.dumps(
                        [
                            im.width,
                            base64.b64encode(im.convert("RGBA").tobytes()).decode(),
                        ]
                    ),
                    file=node.stdin,
                    flush=True,
                )
                value = json.loads(node.stdout.readline())
                reader, fmt = "qrcode-reader", ""
            assert value and value != data
            w.writerow(
                [r["file"], reader, fmt, data, json.dumps(value, ensure_ascii=True)]
            )
    node.stdin.close()
    assert node.wait() == 0
