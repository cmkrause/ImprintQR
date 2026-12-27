import base64, json, subprocess, io
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
import zxingcpp
from imprintqr import core

folder = Path("build/3e")
node = None


def decode(images, data):
    global node
    if node is None:
        node = subprocess.Popen(
            ["node", "experiments/resilience/decode.mjs"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
    print(
        json.dumps(
            [data] + [base64.b64encode(i.convert("RGBA").tobytes()).decode() for i in images]
        ),
        file=node.stdin,
        flush=True,
    )
    result = node.stdout.readline().strip()
    assert len(result) == len(images)
    return result


def zx(im, data):
    q = zxingcpp.read_barcode(im, text_mode=zxingcpp.TextMode.Plain)
    return "0" if q is None else "1" if q.text == data else "X"


def samples(src, i):
    rng = np.random.default_rng(12200 + i)
    for n in (round(src.width / 8 * rng.uniform(2.35, 3.35)), 144):

        def project(im, k=0):
            # Inverse perspective, anchored at top left
            return im.resize((n, n), Image.Resampling.LANCZOS).transform(
                (n, n),
                Image.Transform.PERSPECTIVE,
                (1 + k, 0, x, 0, 1 + k, y, k / n, 0),
                Image.Resampling.BICUBIC,
                fillcolor="white",
            )

        x, y = rng.uniform(-0.5, 0.5, 2)
        a = project(src)
        yield a
        yield a.filter(ImageFilter.GaussianBlur(0.83))
        yield project(src, 0.19)
        yield project(src.filter(ImageFilter.MinFilter(3)))
        yield project(src.filter(ImageFilter.MaxFilter(3)))
        yield a.filter(ImageFilter.Kernel((3, 3), [0, 0, 0, 1, 1, 1, 0, 0, 0], 3))
        arr = np.asarray(a, dtype=float)
        yield Image.fromarray((arr * 0.36 + np.linspace(12, 155, n)[None, :, None]).astype("uint8"))
        buf = io.BytesIO()
        Image.fromarray(np.clip(arr + rng.normal(0, 25, (n, n, 1)), 0, 255).astype("uint8")).save(
            buf, "JPEG", quality=32
        )
        buf.seek(0)
        yield Image.open(buf).convert("RGB")


def run(c):
    i = c["id"]
    out = folder / f"case{i}.json"
    if out.exists():
        return
    p, j = [json.loads((folder / f"{a}{i}.json").read_text()) for a in ("py", "js")]
    lines = c["imprint"]
    overlay = core._make_text_overlay(
        tuple(core._text_bitmap(t) for t in lines),
        core._normalize_colors(c["colors"], len(lines)),
        {"block": "box", "lines": "boxes", "outline": "outline"}[c["background"]],
    )
    rows = []
    for v, e in sorted({(a["v"], a["ec"]) for a in (p, j)}):
        for m in range(8):
            d = c["data"]
            mat = core._candidate_matrix(core._encode(d, v, e, m, "byte"), overlay)
            for a in (p, j):
                if (v, e, m) == (a["v"], a["ec"], a["winner"]):
                    raw = (
                        bytes.fromhex(a["pixels"])
                        if a is p
                        else np.frombuffer(base64.b64decode(a["pixels"]), np.uint8)
                        .reshape(-1, 4)[:, :3]
                        .tobytes()
                    )
                    assert raw == core._render(mat, 1, 0).tobytes(), (i, m, a is p)
            images = list(samples(core._render(mat, 8), i))
            js = decode([core._render(mat, 4)] + images, d)
            py = "".join(zx(im, d) for im in [core._render(mat)] + images)
            rows.append([i, v, e, m, core._mask_penalty(mat), py, js])
    for a, col in [(p, 5), (j, 6)]:
        valid = [r[3] for r in rows if r[1:3] == [a["v"], a["ec"]] and r[col][0] == "1"]
        assert a["winner"] in valid and (
            len(valid) == a["valid"] if a is p else valid == sorted(a["masks"])
        ), (i, valid, a is p)
    out.write_text(json.dumps(rows))


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as pool:
        list(
            pool.map(
                run,
                map(
                    json.loads,
                    Path("experiments/resilience/development.jsonl").read_text().splitlines(),
                ),
            )
        )
