"""Freeze a small descriptive stress panel before generating captures."""

from pathlib import Path
import csv, sys
from imprintqr import core
import qrcode

out = Path(sys.argv[1])
out.mkdir(exist_ok=True)
campaigns = (
    (Path(__file__).resolve().parents[1] / "variants" / "campaigns.txt")
    .read_text()
    .splitlines()
)
medium = "https://openqr.uk/r/aB3xK9"
urls = [
    ("short", "https://oqr.to/aB3xK"),
    ("med", medium),
    (
        "long",
        medium + "?utm_source=print&utm_medium=poster&utm_campaign=launch2026&v=2",
    ),
]
urls.extend(
    (f"campaign{n}", campaigns[n - 1]) for n in (1, 2, 4, 5, 11, 12, 13, 18, 24)
)
assert core.ALGORITHM_VERSION == "0.7"
with open("panel.csv", "w") as f, open(out / "urls.txt", "w") as private:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "id source bytes label color background version ec mask spare plain_version".split()
    )
    for i, (source, s) in enumerate(urls):
        normal = qrcode.QRCode(box_size=16, border=4)
        normal.add_data(s)
        normal.make(fit=True)
        for j, label in enumerate(("JOIN", "GEOG|001")):
            idx = 2 * i + j
            color = ["#202020", "#0054a4", "#f58220"][(i // 3 + j) % 3]
            style = ["block", "lines", "outline"][(i + j) % 3]
            qr = core.generate(s, label.split("|"), colors=color, background=style)
            raw = core._encode(s, qr.version, qr.error_correction, qr.mask, "byte")
            core._render(qr.matrix, 16, 4).save(out / f"{idx}-I.png")
            core._render(core._candidate_matrix(raw, None), 16, 4).save(
                out / f"{idx}-M.png"
            )
            normal.make_image().convert("RGB").save(out / f"{idx}-N.png")
            w.writerow(
                [
                    idx,
                    source,
                    len(s),
                    label,
                    color,
                    style,
                    qr.version,
                    qr.error_correction,
                    qr.mask,
                    qr.diagnostics.weakest_margin,
                    normal.version,
                ]
            )
            print(s, file=private)
