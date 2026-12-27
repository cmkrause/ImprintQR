from report import safe
from probe import encode, history, cases, core, damage, overlay
import zxingcpp

for row in safe:
    i = int(row["id"])
    c = cases[i]
    a = history[i, "resilient"]
    v = int(a["version"])
    ec = a["ec"]
    raw = encode(c["data"], v, ec, int(row["mask"]), True)
    mat = core._candidate_matrix(raw, overlay(c))
    assert damage(raw, mat, v, ec)[0] >= 1
    for s in range(3, 17):
        result = zxingcpp.read_barcode(
            core._render(mat, s), text_mode=zxingcpp.TextMode.Plain
        )
        assert (
            result
            and result.bytes == c["data"].encode("utf8")
            and result.text == c["data"]
        )
print("Verified bytes and text at all 14 scales on 12 ECI candidates")
