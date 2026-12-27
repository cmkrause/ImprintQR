"""Exploratory panel. No change to the original holdout scores."""

import base64, csv, json, sys, subprocess
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import cv2, jpype, zxing
from pyzbar.pyzbar import decode as zbar, ZBarSymbol

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "resilience"))
from sweep import core, samples, zx, np
from imprintqr.damage import damage

cases = list(
    map(json.loads, (root.parent / "resilience/holdout.jsonl").read_text().splitlines())
)
with (root.parent / "validation/outcomes.csv").open() as f:
    history = {
        (int(r["id"]), r["mode"]): r for r in csv.DictReader(f) if r["engine"] == "py"
    }
names = "cpp zbar opencv aruco wechat java jsqr zxingjs nuintun qr reader".split()
cv2.setNumThreads(1)
node = None


def init():
    global node, cv, aruco, wechat, j
    node = subprocess.Popen(
        ["node", "build/compat/readers.mjs"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    cv = cv2.QRCodeDetector()
    aruco = cv2.QRCodeDetectorAruco()
    wechat = cv2.wechat_qrcode_WeChatQRCode()
    jpype.startJVM(
        "-Xmx192m",
        "-XX:ActiveProcessorCount=1",
        classpath=[str(Path(zxing.__file__).parent / "java/core.jar")],
        convertStrings=True,
    )
    j = jpype.JPackage("com").google.zxing


def read(im, d):
    if node is None:
        init()
    print(
        json.dumps([d, base64.b64encode(im.convert("RGBA").tobytes()).decode()]),
        file=node.stdin,
        flush=True,
    )
    a = np.asarray(im)
    bgr = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)

    def compare(value):
        return "0" if not value else "1" if value == d else "X"

    def op(det):
        try:
            return compare(det.detectAndDecode(bgr)[0])
        except UnicodeError:
            return "X"
        except cv2.error:
            return "E"

    vals = zbar(im, symbols=[ZBarSymbol.QRCODE])
    result = zx(im, d) + (
        "0" if not vals else "1" if [r.data for r in vals] == [d.encode()] else "X"
    )
    result += op(cv) + op(aruco)
    try:
        vals = wechat.detectAndDecode(bgr)[0]
        result += "0" if not vals else "1" if list(vals) == [d] else "X"
    except cv2.error:
        result += "E"
    except UnicodeError:
        result += "X"
    rgb = (
        np.asarray(im.convert("RGBA"), dtype=np.uint8)
        .view(">u4")
        .ravel()
        .astype(np.uint32)
    )
    source = j.RGBLuminanceSource(
        im.width, im.height, jpype.JArray(jpype.JInt)((rgb >> 8).astype(np.int32))
    )
    try:
        result += compare(
            j.qrcode.QRCodeReader()
            .decode(j.BinaryBitmap(j.common.HybridBinarizer(source)))
            .getText()
        )
    except j.ReaderException:
        result += "0"
    result += node.stdout.readline().strip()
    assert len(result) == len(names), result
    return result


def overlay(c):
    lines = c["imprint"]
    return core._make_text_overlay(
        tuple(core._text_bitmap(t) for t in lines),
        core._normalize_colors(c["colors"], len(lines)),
        {"block": "box", "lines": "boxes", "outline": "outline"}[c["background"]],
    )


def matrix(c, v, ec, m, plain=False):
    raw = core._encode(c["data"], v, ec, m, "byte")
    return core._candidate_matrix(raw, None if plain else overlay(c))


def group(i):
    c = cases[i]
    cache = {}
    out = []
    for mode in ("resilient", "fast", "plain"):
        r = history[i, "resilient" if mode == "plain" else mode]
        key = (int(r["version"]), r["ec"], int(r["mask"]), mode == "plain")
        if key not in cache:
            mat = matrix(c, *key)
            images = [core._render(mat, s) for s in (4, 8, 16)]
            if mode != "plain":
                path = Path(f"build/hold/py-{mode}-{i}.rgba")
                if path.exists():
                    assert (
                        core._render(mat, 1, 0).convert("RGBA").tobytes()
                        == path.read_bytes()
                    )
            scores = [read(im, c["data"]) for im in images]
            scores.extend(read(im, c["data"]) for im in samples(images[1], i + 70000))
            cache[key] = ["".join(v) for v in zip(*scores)]
        out.append([i, mode, *cache[key]])
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool, (root / "panel.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "mode", *names])
        for rows in pool.map(group, range(72)):
            w.writerows(rows)
            f.flush()
