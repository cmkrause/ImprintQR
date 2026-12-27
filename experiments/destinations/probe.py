from audit import root, history, cases, core, csv
from panel import overlay, damage, names, read, samples
from extra import check
from concurrent.futures import ProcessPoolExecutor
from qrcode import QRCode, util, base, constants


def encode(d, v, ec, m, eci):
    q = QRCode(
        version=v,
        error_correction=getattr(constants, "ERROR_CORRECT_" + ec),
        mask_pattern=m,
        border=0,
    )
    buf = util.BitBuffer()
    if eci:
        buf.put(7, 4)
        buf.put(26, 8)
    data = d.encode("utf8")
    buf.put(4, 4)
    buf.put(len(data), util.length_in_bits(4, v))
    for byte in data:
        buf.put(byte, 8)
    blocks = base.rs_blocks(v, q.error_correction)
    capacity = sum(b.data_count for b in blocks) * 8
    assert len(buf) <= capacity
    buf.put(0, min(4, capacity - len(buf)))
    buf.put(0, -len(buf) % 8)
    for j in range((capacity - len(buf)) // 8):
        buf.put([236, 17][j % 2], 8)
    q.data_cache = util.create_bytes(buf, blocks)
    q.makeImpl(False, m)
    if not eci:
        assert q.modules == core._encode(d, v, ec, m, "byte")
    return q.modules


def run(i):
    r = history[i, "resilient"]
    v = int(r["version"])
    ec = r["ec"]
    orig = int(r["mask"])
    c = cases[i]
    d = c["data"]
    ov = overlay(c)
    eci = c["kind"] == "unicode"
    rows = []

    def test(raw, m, kind, stress):
        mat = core._candidate_matrix(raw, None if kind == "plain" else ov)
        ims = [core._render(mat, s) for s in (4, 8, 16)]
        if stress:
            ims.extend(samples(ims[1], 70000 + i))
        scores = [read(im, d) + check(im, d) for im in ims]
        rows.append(
            [
                i,
                int(eci),
                kind,
                m,
                *damage(raw, mat, v, ec),
                *map("".join, zip(*scores)),
            ]
        )

    if eci:
        encode(d, v, ec, orig, False)
    options = []
    for m in range(8):
        raw = encode(d, v, ec, m, eci)
        margin, words = damage(raw, core._candidate_matrix(raw, ov), v, ec)
        if margin >= 1:
            options.append((-margin, words, m))
        if not eci or m == orig:
            for kind in ["plain", "ink"]:
                test(raw, m, kind, eci)
    if eci and options:
        m = min(options)[2]
        if m != orig:
            test(encode(d, v, ec, m, True), m, "ranked", True)
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool, (root / "probe.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "eci", "kind", "mask", "margin", "words", *names, "quirc"])
        for group in pool.map(run, [5, 47, *range(4, 72, 6)]):
            w.writerows(group)
            f.flush()
