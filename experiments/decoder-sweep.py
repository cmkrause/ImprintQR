"""Cross-check both generators with the other decoder and identical degraded images."""

import csv
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image
from imprintqr import core
import zxingcpp

labels = [
    "QR",
    "GEOG 001",
    "LAB|03",
    "CAFÉ",
    "JOIN",
    "A→B",
    "Q&A",
    "MENU",
    "CHECK|IN",
    "MAP",
    "WIFI",
    "VIDEO",
    "3:30",
    "COS",
    "QUIZ",
    "GO",
]
data = ["https://example.org/course/" + str(i) for i in range(len(labels))]
data[3] += "/café/東京"
data[5] = "🌎 Earth science"
data[7] += "?" + "abc123" * 15
data[9] = "1234567890" * 10
data[10] = "WIFI:T:WPA;S:Example;P:sample-only;;"
data[12] = "München – Δοκιμή"
data[15] += "?id=" + "abc123" * 40
cases = [
    dict(
        data=data[i],
        imprint=label.split("|"),
        profile=profile,
        background=["block", "lines", "outline"][i % 3],
        colors=["#000000", "#0054a4", "#344e41", "#832451"][i % 4],
    )
    for i, label in enumerate(labels)
    for profile in ("fast", "resilient")
]

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "cases.json").write_text(json.dumps(cases))
    js = subprocess.Popen(
        [
            "node",
            "--input-type=module",
            "-e",
            """
      import {generate} from 'imprintqr';
      import {readFileSync,writeFileSync} from 'node:fs';
      const dir=process.argv[1]+"/";
      for(const [i,options] of JSON.parse(readFileSync(dir+"cases.json")).entries()){
        const q=await generate(options);
        writeFileSync(dir+i+".png",await q.toPNG());
        writeFileSync(dir+i+".json",JSON.stringify([q.version,q.errorCorrection,q.mask]));
      }
    """,
            tmp,
        ]
    )
    rows = []

    def samples(image, n):
        yield image
        for p in core._RESILIENCE_PROFILES:
            yield core._degraded_sample(image, n, *p)

    for i, c in enumerate(cases):
        q = core.generate(**c)
        for k, im in enumerate(samples(q.image, q.module_count)):
            (root / f"{i}-{k}.rgba").write_bytes(im.convert("RGBA").tobytes())
        rows.append(
            [
                "python",
                i,
                "|".join(c["imprint"]),
                c["profile"],
                c["background"],
                q.version,
                q.error_correction,
                q.mask,
            ]
        )
    if js.wait():
        raise RuntimeError("JavaScript generation failed")
    decoded = json.loads(
        subprocess.check_output(
            [
                "node",
                "--input-type=module",
                "-e",
                """
      import jsQR from 'jsqr';
      import {readFileSync} from 'node:fs';
      const dir=process.argv[1]+"/";
      console.log(JSON.stringify(JSON.parse(readFileSync(dir+"cases.json")).map(({data},i)=>
        Array.from({length:7},(_,k)=>{
          const p=new Uint8ClampedArray(readFileSync(dir+i+"-"+k+".rgba"));
          const side=Math.sqrt(p.length/4);
          return Number(jsQR(p,side,side,{inversionAttempts:"dontInvert"})?.data===data);
        }))));
    """,
                tmp,
            ]
        )
    )
    for i, c in enumerate(cases):
        meta = json.loads((root / f"{i}.json").read_text())
        with Image.open(root / f"{i}.png") as im:
            ok = [int(core._decodes_exactly(s, c["data"])) for s in samples(im, 17 + 4 * meta[0])]
        rows.append(["js", i, *rows[i][2:5], *meta, *ok])
        rows[i].extend(decoded[i])
with open("experiments/decoder-results.csv", "w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "generator case label profile background version ec mask clean d1 d2 d3 d4 d5 d6".split()
    )
    w.writerows(rows)
for engine in ("python", "js"):
    for profile in ("fast", "resilient"):
        group = [r for r in rows if r[0] == engine and r[3] == profile]
        print(
            engine,
            profile,
            sum(r[8] for r in group),
            sum(sum(r[9:]) for r in group),
            "clean misses",
            [r[2] for r in group if not r[8]],
        )
