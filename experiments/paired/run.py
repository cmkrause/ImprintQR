"""Run from repository root. See README for dependency setup."""

import csv, os, random, string, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import qrcode
from PIL import Image
import imprintqr
from imprintqr import core

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "compatibility"))
readers = (
    "cpp zbar opencv aruco wechat java jsqr zxingjs nuintun qr reader quirc".split()
)
labels = [
    "QR",
    "MENU",
    "204",
    "TEST",
    "SCAN|ME",
    "TRY|IT",
    "GEOG|001",
    "CHECK|IN",
    "TRAIL|MAP",
    "JOIN",
    "2027",
    "GET|INFO",
]
palette = ["#000000", "#202020", "#0054a4", "#1b4840", "#9b3522", "#f58220"]
fields = "id family label style colors imver ec mask spare normalver".split() + [
    "I",
    "N",
    "M",
]


def case(i):
    r = random.Random(492710 * 10000 + i)
    token = lambda n: "".join(r.choices(string.ascii_letters + string.digits, k=n))
    family = r.choice(["short", "attendance", "long", "text", "unicode"])
    data = {
        "short": lambda: "https://ex.org/" + token(r.randint(5, 14)),
        "attendance": lambda: "https://example.org/courses/"
        + str(r.randint(100, 999))
        + "/attendance?session="
        + token(12)
        + "&code="
        + token(16),
        "long": lambda: "https://example.com/forms/submit?token="
        + token(r.randint(68, 155)),
        "text": lambda: "ROOM "
        + str(r.randint(100, 999))
        + " PASS "
        + token(10).upper(),
        "unicode": lambda: r.choice(
            ["Café Málaga ", "東京 駅 ", "Δοκιμή ", "رحلة ", "🌍 地図 "]
        )
        + token(r.randint(9, 39)),
    }[family]()
    label = r.choice(labels)
    style = r.choice(["block", "lines", "outline"])
    colors = [r.choice(palette) for _ in label.split("|")]
    return family, data, label, style, colors


def pictures(i):
    family, data, label, style, colors = case(i)
    normal = qrcode.QRCode(box_size=8, border=4)
    normal.add_data(data)
    normal.make(fit=True)
    plain = normal.make_image().convert("RGB")
    try:
        qr = imprintqr.generate(data, label.split("|"), colors=colors, background=style)
    except (core.GenerationError, core.CapacityError):
        return (
            [i, family, label, style, "/".join(colors), 0, "", "", 0, normal.version],
            data,
            [None, plain, None],
        )
    raw = core._encode(data, qr.version, qr.error_correction, qr.mask, qr.encoding)
    base = core._candidate_matrix(raw, None)
    return (
        [
            i,
            family,
            label,
            style,
            "/".join(colors),
            qr.version,
            qr.error_correction,
            qr.mask,
            qr.diagnostics.weakest_margin,
            normal.version,
        ],
        data,
        [core._render(qr.matrix, 8), plain, core._render(base, 8)],
    )


def frames(src, i):
    import panel

    yield src.resize((src.width // 2,) * 2, Image.Resampling.NEAREST)
    for j, im in enumerate(panel.samples(src, 930000 + i)):
        if j in (8, 9, 10, 15):
            yield im


def run(i):
    import panel
    from extra import check

    assert panel.names == readers[:-1]
    row, data, images = pictures(i)
    for src in images:
        if src is None:
            row.append("-" * 60)
            continue
        row.append(
            "".join(panel.read(im, data) + check(im, data) for im in frames(src, i))
        )
        assert len(row[-1]) == 60
    return row


if __name__ == "__main__":
    target = root / "reads.csv"
    rows = {}
    if target.exists():
        with target.open() as f:
            for row in csv.DictReader(f):
                if row["M"] and len(row["M"]) == 60:
                    rows[int(row["id"])] = [row[k] for k in fields]
    assert len({case(i)[1] for i in range(1000)}) == 1000
    start = time.monotonic()
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", "7"))) as pool, target.open(
        "w", buffering=1
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields)
        for i in sorted(rows):
            w.writerow(rows[i])
        for n, row in enumerate(
            pool.map(run, [i for i in range(1000) if i not in rows]), 1
        ):
            w.writerow(row)
            if n % 25 == 0:
                print(n, round(time.monotonic() - start, 1), flush=True)
