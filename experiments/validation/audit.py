"""Reopen every export and score exact reads. Reuse outcomes only for pixel-identical images."""

import csv, ctypes as ct, io, json, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
import numpy as np

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "resilience"))
from sweep import core, samples, zx, decode
from imprintqr.damage import damage

cases = list(
    map(json.loads, (root.parent / "resilience/holdout.jsonl").read_text().splitlines())
)
assert [c["id"] for c in cases] == list(range(72))
folder = Path("build/hold")


def bind(lib, name, restype, *args):
    f = getattr(ct.CDLL(lib), name)
    f.argtypes = args
    f.restype = restype
    return f


ptr = ct.c_void_p
rsvg = "librsvg-2.so.2"
gdk = "libgdk_pixbuf-2.0.so.0"
parse = bind(rsvg, "rsvg_handle_new_from_data", ptr, ct.c_char_p, ct.c_size_t, ptr)
raster = bind(rsvg, "rsvg_handle_get_pixbuf", ptr, ptr)
width, height, stride, channels = [
    bind(gdk, "gdk_pixbuf_get_" + k, ct.c_int, ptr)
    for k in ("width", "height", "rowstride", "n_channels")
]
pixels = bind(gdk, "gdk_pixbuf_get_pixels", ptr, ptr)
release = bind("libgobject-2.0.so.0", "g_object_unref", None, ptr)


def svg(raw):
    # Only the local synthetic exports created by the two generators.
    handle = parse(raw, len(raw), None)
    assert handle
    pix = raster(handle)
    release(handle)
    assert pix
    try:
        w, h = width(pix), height(pix)
        assert channels(pix) == 4 and stride(pix) == 4 * w
        return Image.frombytes("RGBA", (w, h), ct.string_at(pixels(pix), 4 * w * h))
    finally:
        release(pix)


def run(c):
    i = c["id"]
    d = c["data"]
    out = []
    cache = {}
    lines = c["imprint"]
    overlay = core._make_text_overlay(
        tuple(core._text_bitmap(t) for t in lines),
        core._normalize_colors(c["colors"], len(lines)),
        {"block": "box", "lines": "boxes", "outline": "outline"}[c["background"]],
    )
    w, h = overlay.foreground.size
    for engine in ("py", "js"):
        for mode in ("legacy", "fast", "resilient"):
            path = folder / f"{engine}-{mode}-{i}"
            info = json.loads(path.with_suffix(".json").read_text())
            rec = dict(
                id=i,
                engine=engine,
                mode=mode,
                error=info.get("error", ""),
                ms=info.get("ms", ""),
            )
            out.append(rec)
            if rec["error"]:
                rec.update(stress="0" * 48)
                continue
            v, ec, m = info["version"], info["level"], info["mask"]
            n = 17 + 4 * v
            rgba = path.with_suffix(".rgba").read_bytes()
            mat = np.frombuffer(rgba, np.uint8).reshape(n, n, 4)
            raw = core._encode(d, v, ec, m, "byte")
            state = core._candidate_matrix(raw, overlay)
            margin, words = damage(raw, state, v, ec)
            if mode != "legacy":
                assert (margin, words) == (info["margin"], info["words"])
            same = np.array_equal(mat[:, :, :3], state) and np.all(mat[:, :, 3] == 255)
            region = mat[
                (n - h) // 2 : (n - h) // 2 + h, (n - w) // 2 : (n - w) // 2 + w, :3
            ]
            mask = np.asarray(overlay.foreground, dtype=bool)
            blank = np.asarray(overlay.white_area, dtype=bool) & ~mask
            art = np.array_equal(
                region[mask], np.asarray(overlay.colors)[mask]
            ) and np.all(region[blank] == 255)
            rec.update(
                version=v,
                ec=ec,
                mask=m,
                margin=margin,
                words=words,
                modules=n,
                side=(n + 8) * 16,
                art=int(art),
                grid=int(same),
                refusals=" ".join(info["errors"]),
            )
            if rgba not in cache:
                base = Image.frombytes("RGBA", (n, n), rgba)
                quiet = Image.new("RGBA", (n + 8, n + 8), "white")
                quiet.paste(base, (4, 4))
                images = [
                    quiet.resize(((n + 8) * s,) * 2, Image.Resampling.NEAREST)
                    for s in range(1, 17)
                ]
                reads = ["", ""]
                for im in images:
                    reads[0] += zx(im.convert("RGB"), d)
                    reads[1] += decode([im], d)
                stressed = ["", ""]
                for offset in [40000, 50000, 60000]:
                    batch = list(samples(images[7].convert("RGB"), i + offset))
                    stressed[0] += "".join(zx(im, d) for im in batch)
                    stressed[1] += decode(batch, d)
                cache[rgba] = (reads, stressed)
            reads, stressed = cache[rgba]
            rec["stress"] = stressed[1 if engine == "py" else 0]
            base = Image.frombytes("RGBA", (n, n), rgba)
            quiet = Image.new("RGBA", (n + 8, n + 8), "white")
            quiet.paste(base, (4, 4))
            for ext in ["png", "svg"]:
                outcomes = ["", ""]
                bad = []
                for s in range(1, 17):
                    if str(s) + ext in info["errors"]:
                        outcomes = [x + "R" for x in outcomes]
                        continue
                    data = Path(f"{path}-{s}.{ext}").read_bytes()
                    im = (
                        svg(data)
                        if ext == "svg"
                        else Image.open(io.BytesIO(data)).convert("RGBA")
                    )
                    expected = quiet.resize(
                        ((n + 8) * s,) * 2, Image.Resampling.NEAREST
                    )
                    if im.size == expected.size and im.tobytes() == expected.tobytes():
                        outcomes = [x + y[s - 1] for x, y in zip(outcomes, reads)]
                    else:
                        bad.append(str(s))
                        outcomes[0] += zx(im.convert("RGB"), d)
                        outcomes[1] += decode([im], d)
                rec[ext + "ZX"], rec[ext + "JS"] = outcomes
                rec[ext + "Mismatch"] = " ".join(bad)
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool, (root / "outcomes.csv").open("w") as f:
        pending = []
        for c in cases:
            i = c["id"]
            if len(list(folder.glob(f"*-*-{i}.json"))) < 6:
                raise FileNotFoundError(f"Missing generation results for {i}")
            pending.append(pool.submit(run, c))
        for i, j in enumerate(pending):
            result = j.result()
            if i == 0:
                writer = csv.DictWriter(
                    f,
                    "id engine mode error ms version ec mask margin words modules side art grid refusals stress pngZX pngJS pngMismatch svgZX svgJS svgMismatch".split(),
                    lineterminator="\n",
                )
                writer.writeheader()
            writer.writerows(result)
            f.flush()
