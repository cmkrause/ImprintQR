"""Compare independent mappers on an identical sparse pattern at every layout."""

import json, subprocess
from imprintqr import core
from imprintqr.damage import damage

results = json.loads(
    subprocess.check_output(["node", "experiments/resilience/layouts.mjs"])
)
assert len(results) == 160
for v, ec, margin, words in results:
    raw = core._encode("x", v, ec, 0, "byte")
    mat = core._candidate_matrix(raw, None)
    for i in range(len(raw) ** 2):
        if (i * 17 + i // 31) % 59 < 3:
            y, x = divmod(i, len(raw))
            mat[y][x] = tuple(255 - c for c in mat[y][x])
    assert damage(raw, mat, v, ec) == (margin, words), (v, ec)
print("160 block layouts matched")
