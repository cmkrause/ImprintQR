from study import (
    encode,
    base,
    constants,
    core,
    overlay,
    damage,
    compare,
    subprocess,
    json,
)
import zxingcpp

for v in [1, 9, 10, 26, 27, 40]:
    for ec in "LMQH":
        capacity = sum(
            b.data_count
            for b in base.rs_blocks(v, getattr(constants, "ERROR_CORRECT_" + ec))
        )
        limit = capacity - (3 if v < 10 else 4)
        d = "é" + "x" * (limit - 2)
        c = dict(data=d, imprint=["A"], colors=["#000000"], background="lines")
        raw = encode(d, v, ec, 2, True)
        mat = core._candidate_matrix(raw, overlay(c))
        compare(c, v, ec, 2, True, mat, *damage(raw, mat, v, ec), [])
        plain = core._render(core._candidate_matrix(raw, None), 5)
        val = zxingcpp.read_barcode(plain, text_mode=zxingcpp.TextMode.Plain)
        assert val and val.bytes == d.encode() and val.text == d, (v, ec)
        try:
            encode(d + "x", v, ec, 2, True)
        except AssertionError:
            pass
        else:
            raise AssertionError("overflow accepted")
        c["data"] += "x"
        request = json.dumps(dict(c=c, v=v, ec=ec, m=2, eci=True, scales=[]))
        result = subprocess.run(
            ["node", "build/centered.mjs"],
            input=request + "\n",
            capture_output=True,
            text=True,
        )
        assert result.returncode and "RangeError: ECI capacity" in result.stderr, (
            v,
            ec,
            result.stderr[:250],
        )
print("24 capacity boundaries passed in both encoders")
