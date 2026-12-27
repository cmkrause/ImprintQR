"""Deterministic synthetic cases. Keep holdout labels and destinations disjoint."""

import json
import random
from pathlib import Path

LABELS = {
    "development": [
        "A QR GO 42 Q3 ↑".split(),
        "MAP LAB COS PAY GPS V3".split(),
        "QUIZ WIFI CAFÉ JOIN MENU 3:30".split(),
        "GEOG001 VIDEO CHECK ACCESS CANVAS SURVEY".split(),
        "LAB|03 MAP|A1 QUIZ|02 COS|GIS GO|→ QR|7".split(),
        "A|B|C LAB|3|PM 1|2|3 GO|TO|4 Q|&|A V|I|P".split(),
    ],
    "holdout": [
        ["X", "99"],
        ["NEW", "YES"],
        ["ROOM", "TEST"],
        ["FIELD", "VOTE"],
        ["BUS|01", "ROW|B"],
        ["N|E|W", "AM|12|PM"],
    ],
}
KINDS = ["short", "url", "attendance", "numeric", "unicode", "long"]
COLORS = ["#000000", "#0054a4", "#913c32", "#f58220", "#959595", "#146048"]
BACKGROUNDS = ["block", "lines", "outline"]


def cases(split="development"):
    rng = random.Random({"development": 31571, "holdout": 90217}[split])
    serial = 0
    for group, labels in enumerate(LABELS[split]):
        for j, label in enumerate(labels):
            for k, kind in enumerate(KINDS):
                token = "".join(rng.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=8))
                host = "https://" + split + ".example.org/"
                payloads = [
                    token,
                    host + "go/" + token,
                    host + "attendance/ResponsePage.aspx?id=" + token * 8 + "&session=" + token,
                    "".join(rng.choices("0123456789", k=80)),
                    host + "café/東京/🌎/" + token,
                    host + "form?id=" + token * 30,
                ]
                mode = BACKGROUNDS[(group + j + 2 * k) % 3]
                ink = COLORS[(group + 2 * j + k) % 6]
                lines = label.split("|")
                colors = [ink if i % 2 == 0 else "#242b44" for i in range(len(lines))]
                yield dict(
                    id=serial,
                    kind=kind,
                    group=group,
                    data=payloads[k],
                    imprint=lines,
                    background=mode,
                    colors=colors,
                )
                serial += 1


if __name__ == "__main__":
    folder = Path(__file__).parent
    for split in LABELS:
        with (folder / (split + ".jsonl")).open("w", encoding="utf8") as f:
            for case in cases(split):
                print(json.dumps(case, ensure_ascii=False, separators=(",", ":")), file=f)
