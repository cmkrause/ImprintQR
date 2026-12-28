"""Trace the former JavaScript choice against both native validators."""

from ablation import grid, core, case, root
import base64, csv, json, subprocess

data = case(245)[1]
with subprocess.Popen(
    ["node", str(root / "validate.mjs")],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
) as p, (root / "trace.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "v",
            "ec",
            "mask",
            "margin96",
            "margin128",
            "margin160",
            "scale",
            "zxingcpp",
            "jsqr",
        ]
    )
    for v, m in [(3, 3), (5, 2)]:
        matrix, _ = grid(245, v, "H", m)
        raw = core._encode(data, v, "H", m, "byte")
        margins = [
            core.damage(raw, matrix, v, "H", t)[0] for t in (96000, 128000, 160000)
        ]
        for scale in (3, 4, 5, 6, 8, 10, 12, 16):
            im = core._render(matrix, scale)
            image = base64.b64encode(im.convert("RGBA").tobytes()).decode()
            print(json.dumps([im.width, image, data]), file=p.stdin, flush=True)
            w.writerow(
                [
                    v,
                    "H",
                    m,
                    *margins,
                    scale,
                    int(core._decodes_exactly(im, data)),
                    int(p.stdout.readline()),
                ]
            )
    p.stdin.close()
    assert p.wait() == 0
