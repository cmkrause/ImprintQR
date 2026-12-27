from benchmark import root, base, fixture, csv, sys
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
import io, cairosvg, zxingcpp

sys.path.insert(0, str(root.parent / "compatibility"))
from panel import read, samples, names
from extra import check


def run(i):
    c = fixture(i)[0]
    d = c["data"]
    out = []
    cache = {}
    for profile in ["fast", "resilient"]:
        grids = []
        for engine in ["py", "browser"]:
            path = base / f"{engine}-{i}-{profile}"
            grid = path.with_suffix(".rgba").read_bytes()
            grids.append(grid)
            n = int((len(grid) / 4) ** 0.5)
            modules = Image.frombytes("RGBA", (n, n), grid).convert("RGB")
            expected = Image.new("RGB", (n + 8, n + 8), "white")
            expected.paste(modules, (4, 4))

            def render(s):
                return expected.resize(((n + 8) * s,) * 2, Image.Resampling.NEAREST)

            for ext in ["png", "svg"]:
                raw = path.with_suffix("." + ext).read_bytes()
                if ext == "svg":
                    raw = cairosvg.svg2png(bytestring=raw)
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                assert (
                    im.size == render(16).size and im.tobytes() == render(16).tobytes()
                ), (i, profile, engine, ext)
                q = zxingcpp.read_barcode(im, text_mode=zxingcpp.TextMode.Plain)
                assert q and q.bytes == d.encode() and q.text == d, (
                    i,
                    profile,
                    engine,
                    ext,
                )
        assert grids[0] == grids[1], (i, profile)
        if grid not in cache:
            images = [render(s) for s in [4, 8, 16]]
            scores = [
                read(im, d) + check(im, d)
                for im in [*images, *samples(images[1], 95000 + i)]
            ]
            cache[grid] = list(map("".join, zip(*scores)))
        out.append([i, profile, *cache[grid]])
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool, (root / "scans.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "profile", *names, "quirc"])
        for batch in pool.map(run, range(36)):
            w.writerows(batch)
            f.flush()
