import csv, sys
from pathlib import Path
from trial import *

urls = {i: s for i, src, s in csv.reader(open("inputs.csv"))}
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow("id art floor rejected verified".split())
for r in csv.DictReader(open("rescue.csv")):
    i = r["id"]
    s = urls[i]
    v = int(r["v"])
    br = next(
        x
        for x in csv.DictReader(open("trial.csv"))
        if x["id"] == i and x["art"] == r["art"] and x["name"] == "base"
    )
    args = dict(
        imprint=br["label"].split("|"),
        colors=br["color"],
        background=br["style"],
        max_version=v,
    )
    name = r["name"]
    if name.startswith("split"):
        p = len(s) * int(name[-1]) // 4
        parts = ((4, s[:p]), (4, s[p:]))
    else:
        parts = optimal(s, v, (1, 4) if name == "numeric" else (1, 2, 4))[1]
    imp = c.TextImprint(args["imprint"], args["colors"], args["background"])
    ov = c._make_text_overlay(
        tuple(c._text_bitmap(x) for x in imp.text), imp.colors, imp.background
    )
    qr = qrcode.QRCode(
        version=v,
        error_correction=getattr(qrcode.constants, "ERROR_CORRECT_" + r["ec"]),
        border=0,
    )
    for m, x in parts:
        qr.add_data(QRData(x.encode(), mode=m))
    qr.makeImpl(False, int(r["mask"]))
    mat = c._candidate_matrix(qr.modules, ov)
    path = Path("extra") / (i + "-" + r["art"])
    path.mkdir(parents=True, exist_ok=True)
    checks = ""
    for j in [3, 4, 5, 6, 8, 10, 12, 16]:
        im = c._render(mat, j, 4)
        im.save(path / f"{j}.png")
        checks += read(im, s)
    for level in dict.fromkeys(["L", r["ec"]]):
        try:
            c.generate(s, min_error_correction=level, **args)
            failed = 0
        except (c.GenerationError, c.CapacityError):
            failed = 1
        w.writerow([i, r["art"], level, failed, checks])
