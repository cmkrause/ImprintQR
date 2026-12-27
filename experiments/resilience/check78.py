"""Separate scale and decoder effects on the observed development clean miss."""

import json
from pathlib import Path
from sweep import core, zx, decode

c = json.loads(Path(__file__).with_name("development.jsonl").read_text().splitlines()[78])
assert c["id"] == 78 and c["background"] == "block"
overlay = core._make_text_overlay(
    (core._text_bitmap(c["imprint"][0]),), core._normalize_colors(c["colors"], 1), "box"
)
for mask in range(3):
    mat = core._candidate_matrix(core._encode(c["data"], 3, "H", mask, "byte"), overlay)
    images = [core._render(mat, s) for s in (4, 8, 16)]
    print(mask, "".join(zx(im, c["data"]) for im in images), decode(images, c["data"]))
