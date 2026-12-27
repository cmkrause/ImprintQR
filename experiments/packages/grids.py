"""Cross-check against the independent 3E.5d byte stream, including ECI."""

from benchmark import base, root, fixture, csv, sys

sys.path.insert(0, str(root.parent / "destinations"))
from probe import encode, overlay, core

with (root / "py.csv").open() as f:
    for r in csv.DictReader(f):
        if r["repeat"] != "0":
            continue
        c = fixture(int(r["id"]))[0]
        d = c["data"]
        raw = encode(d, int(r["version"]), r["ec"], int(r["mask"]), not d.isascii())
        mat = core._candidate_matrix(raw, overlay(c))
        pixels = core._render(mat, 1, 0).convert("RGBA").tobytes()
        for engine in ["py", "browser"]:
            assert (
                pixels
                == (base / f"{engine}-{r['id']}-{r['profile']}.rgba").read_bytes()
            )
print("144 grids matched reference")
