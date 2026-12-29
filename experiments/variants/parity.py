import json, hashlib
from trial import *

urls = {i: s for i, src, s in csv.reader(open("inputs.csv"))}
for r in csv.DictReader(open("trial.csv")):
    name = r["name"].removeprefix("pool_")
    if name in ("plain", "failed"):
        continue
    i = r["id"]
    s = urls[i]
    v, e, m = int(r["v"]), r["ec"], int(r["mask"])
    if name.startswith("split"):
        p = len(s) * int(name[-1]) // 4
        segs = ((4, s[:p]), (4, s[p:]))
    elif name in ("numeric", "opt"):
        segs = optimal(s, v, (1, 4) if name == "numeric" else (1, 2, 4))[1]
    else:
        segs = ((4, s),)
    q = qrcode.QRCode(
        version=v,
        border=0,
        error_correction=getattr(qrcode.constants, "ERROR_CORRECT_" + e),
    )
    for mode, text in segs:
        q.add_data(QRData(text.encode(), mode=mode))
    q.makeImpl(False, m)
    print(
        json.dumps(
            [
                i,
                r["art"],
                v,
                e,
                m,
                segs,
                hashlib.sha256(np.uint8(q.modules).tobytes()).hexdigest(),
            ]
        )
    )
