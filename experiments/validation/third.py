"""Supplementary ZBar check at native 16 ppm, outside the locked criteria."""

from audit import root, folder, cases, Image, csv
from pyzbar.pyzbar import decode, ZBarSymbol
from collections import Counter

with (root / "zbar.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "engine", "mode", "result"])
    for c in cases:
        cache = {}
        for e in ["py", "js"]:
            for mode in ["legacy", "fast", "resilient"]:
                name = folder / f"{e}-{mode}-{c['id']}-16.png"
                status = "refused"
                if name.exists():
                    with Image.open(name) as im:
                        key = im.convert("RGB").tobytes()
                        if key not in cache:
                            decoded = decode(im, symbols=[ZBarSymbol.QRCODE])
                            cache[key] = (
                                "exact"
                                if [q.data for q in decoded] == [c["data"].encode()]
                                else ("unreadable" if not decoded else "mismatch")
                            )
                        status = cache[key]
                w.writerow([c["id"], e, mode, status])
with (root / "zbar.csv").open() as f:
    print(Counter((r["engine"], r["mode"], r["result"]) for r in csv.DictReader(f)))
