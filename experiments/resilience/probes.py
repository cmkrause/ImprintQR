"""Cache native ranking scores and verify all imprint pixels, including the background."""

import base64, csv, json, subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from imprintqr import core

root = Path(__file__).parent
node = None


def probe(args):
    global node
    if node is None:
        node = subprocess.Popen(
            ["node", str(root / "profile.mjs")],
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
    c, rows = args
    lines = c["imprint"]
    overlay = core._make_text_overlay(
        tuple(core._text_bitmap(t) for t in lines),
        core._normalize_colors(c["colors"], len(lines)),
        {"block": "box", "lines": "boxes", "outline": "outline"}[c["background"]],
    )
    w, h = overlay.foreground.size
    data = c["data"]
    out = []
    for r in rows:
        v, m = int(r["version"]), int(r["mask"])
        assert int(r["id"]) == c["id"]
        mat = core._candidate_matrix(core._encode(data, v, r["ec"], m, "byte"), overlay)
        assert core._mask_penalty(mat) == int(r["penalty"])
        n = len(mat)
        for y in range(h):
            for x in range(w):
                if overlay.foreground.getpixel((x, y)):
                    rgb = overlay.colors.getpixel((x, y))
                elif overlay.white_area.getpixel((x, y)):
                    rgb = (255, 255, 255)
                else:
                    continue
                assert mat[(n - h) // 2 + y][(n - w) // 2 + x] == rgb
        js = py = ""
        if r["jsqr"][0] == "1":
            pixels = core._render(mat, 1, 0).convert("RGBA").tobytes()
            print(
                json.dumps([data, n, base64.b64encode(pixels).decode()]),
                file=node.stdin,
                flush=True,
            )
        if r["zx"][0] == "1":
            py = core._rank([(m, core._render(mat), mat)], data)[1]
        if r["jsqr"][0] == "1":
            js = int(node.stdout.readline())
        out.append([c["id"], m, py, js])
    return out


if __name__ == "__main__":
    cases = list(map(json.loads, (root / "development.jsonl").read_text().splitlines()))
    with (root / "masks.csv").open() as f:
        rows = list(csv.DictReader(f))
    with ProcessPoolExecutor(5) as pool:
        scores = list(
            pool.map(probe, [(c, rows[i * 8 : i * 8 + 8]) for i, c in enumerate(cases)])
        )
    with (root / "profiles.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id", "mask", "pyScore", "jsScore"])
        for group in scores:
            writer.writerows(group)
