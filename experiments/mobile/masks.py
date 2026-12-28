"""Check alternative masks without changing artwork, correction level or version."""

from ablation import root, case, grid, core
import csv, base64, json, subprocess

rows = list(csv.DictReader((root.parent / "paired/reads.csv").open()))


def read(sdk):
    return {
        r["file"]: r["status"] for r in csv.DictReader((root / f"{sdk}.csv").open())
    }


with subprocess.Popen(
    ["node", str(root / "validate.mjs")],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
) as js, (root / "masks.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "id",
            "mask",
            "selected",
            "spare96",
            "spare128",
            "spare160",
            "words",
            "zxingcpp",
            "jsqr",
            "mlkit",
            "vision",
            "eligible_both",
        ]
    )
    lookups = [read(sdk) for sdk in ("mlkit", "vision")]
    for i in [142, 811, 877, 910]:
        _, data, _, bg, _ = case(i)
        v, e = int(rows[i]["imver"]), rows[i]["ec"]
        for m in range(8):
            matrix, _ = grid(i, v, e, m)
            raw = core._encode(data, v, e, m, "byte")
            metrics = [
                core.damage(raw, matrix, v, e, t) for t in (96000, 128000, 160000)
            ]
            margins = [a for a, b in metrics]
            cpp = browser = ""
            for s in (3, 4, 5, 6, 8, 10, 12, 16):
                im = core._render(matrix, s)
                image = base64.b64encode(im.convert("RGBA").tobytes()).decode()
                print(json.dumps([im.width, image, data]), file=js.stdin, flush=True)
                cpp += str(int(core._decodes_exactly(im, data)))
                browser += js.stdout.readline().strip()
            mobiles = [r[f"{i}-{bg}-color-{m}.png"] for r in lookups]
            w.writerow(
                [
                    i,
                    m,
                    int(m == int(rows[i]["mask"])),
                    *margins,
                    metrics[1][1],
                    cpp,
                    browser,
                    *mobiles,
                    int(
                        min(margins) > 0
                        and cpp == browser == "11111111"
                        and mobiles == ["1", "1"]
                    ),
                ]
            )
    js.stdin.close()
    assert js.wait() == 0
