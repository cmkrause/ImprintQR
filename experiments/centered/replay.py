"""Verify saved outputs without rerunning the reader panel."""

from study import root, csv, fixture, encode, core, damage, overlay, compare
from pyzbar.pyzbar import decode, ZBarSymbol
from collections import Counter

counts = Counter()
with (root / "results.csv").open() as f:
    for r in csv.DictReader(f):
        i = int(r["id"])
        c, _, ec = fixture(i)
        v = int(r["version"])
        m = int(r["mask"])
        raw = encode(
            c["data"], v, ec, m, r["arm"] != "implicit" and not c["data"].isascii()
        )
        mat = core._candidate_matrix(raw, overlay(c))
        margin, words = damage(raw, mat, v, ec)
        assert margin >= 1 and (margin, words) == (int(r["reserve"]), int(r["words"]))
        compare(c, v, ec, m, r["arm"] != "implicit", mat, margin, words, [])
        if i != 47:
            for j, s in enumerate((4, 8, 16)):
                result = decode(core._render(mat, s), symbols=[ZBarSymbol.QRCODE])
                status = (
                    "0"
                    if not result
                    else (
                        "1" if [a.data for a in result] == [c["data"].encode()] else "X"
                    )
                )
                assert status == r["zbar"][j]
                if status == "X":
                    assert len(result) == 1
                    counts[r["arm"]] += 1
print("ZBar single nonmatching clean outputs", counts)
