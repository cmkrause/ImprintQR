"""Can compression open a previously capacity-limited version?"""

from trial import *

urls = {i: s for i, src, s in csv.reader(open("inputs.csv"))}
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow("id art bits_saved new_capacity passes".split())
for r in csv.DictReader(open("trial.csv")):
    if r["name"] != "base":
        continue
    uid = r["id"]
    s = urls[uid]
    v = int(r["v"])
    e = r["ec"]
    bits, seg = optimal(s, v, (1, 2, 4))
    saved = 4 + length_in_bits(4, v) + 8 * len(s) - bits
    vm = v - 1
    ok = opening = False
    if vm >= 1:
        lev = getattr(qrcode.constants, "ERROR_CORRECT_" + e)
        cap = sum(b.data_count * 8 for b in qrcode.base.rs_blocks(vm, lev))
        low, parts = optimal(s, vm, (1, 2, 4))
        opening = low <= cap < 4 + length_in_bits(4, vm) + 8 * len(s)
        if opening:
            qr = qrcode.QRCode(version=vm, error_correction=lev, border=0)
            for m, x in parts:
                qr.add_data(QRData(x.encode(), mode=m))
            imp = c.TextImprint(r["label"].split("|"), r["color"], r["style"])
            ov = c._make_text_overlay(
                tuple(c._text_bitmap(x) for x in imp.text), imp.colors, r["style"]
            )
            for mask in range(8):
                qr.makeImpl(False, mask)
                mat = c._candidate_matrix(qr.modules, ov)
                if (
                    mat
                    and min(
                        c.damage(qr.modules, mat, vm, e, t)[0]
                        for t in (96000, 128000, 160000)
                    )
                    >= 1
                    and c._verified(mat, s, 16, 4, True, {}, mask)
                ):
                    ok = True
                    break
    w.writerow([uid, r["art"], saved, int(opening), int(ok)])
