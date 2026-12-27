"""Paired development repeats. No holdout inputs."""

from contextlib import redirect_stdout
import io, json, csv
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
from sweep import core, decode, zx, samples

with redirect_stdout(io.StringIO()):
    from compare_rules import winners, rows, root
cases = list(map(json.loads, (root / "development.jsonl").read_text().splitlines()))
rules = ["fast", "current", "words", "A", "B"]


def matrix(i, m):
    c = cases[i]
    r = rows[8 * i + max(m, 0)]
    lines = c["imprint"]
    overlay = core._make_text_overlay(
        tuple(core._text_bitmap(t) for t in lines),
        core._normalize_colors(c["colors"], len(lines)),
        {"block": "box", "lines": "boxes", "outline": "outline"}[c["background"]],
    )
    raw = core._encode(
        c["data"],
        int(r["version"]),
        r["ec"],
        m if m >= 0 else winners[0][i]["B"],
        "byte",
    )
    mat = core._candidate_matrix(raw, overlay if m >= 0 else None)
    if m >= 0:
        assert core._mask_penalty(mat) == int(r["penalty"])
    return mat


def run(i):
    d = cases[i]["data"]
    results = []
    for m in sorted({p[i][k] for p in winners for k in rules} | {-1}):
        mat = matrix(i, m)
        src = core._render(mat, 8)
        clean = [core._render(mat, s) for s in (4, 6, 8, 16)]
        mid = clean[1]
        mild = [
            mid.rotate(3, resample=Image.Resampling.BICUBIC, fillcolor="white"),
            mid.filter(ImageFilter.GaussianBlur(0.65)),
            mid.resize((mid.width - 7,) * 2, Image.Resampling.LANCZOS)
            .rotate(-2, resample=Image.Resampling.BICUBIC, fillcolor="white")
            .filter(ImageFilter.GaussianBlur(0.45)),
        ]

        def read(images):
            return ["".join(zx(im, d) for im in images), decode(images, d)]

        result = [i, m, *read(clean + mild)]
        for offset in [10000, 20000, 30000]:
            result.extend(read(list(samples(src, i + offset))))
        results.append(result)
    return results


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as pool, (root / "repeat.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("id mask zxBasic jsBasic zx1 js1 zx2 js2 zx3 js3".split())
        for g in pool.map(run, range(216)):
            w.writerows(g)
            f.flush()
