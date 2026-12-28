"""Compare every module and color with the package used by Studio."""

from run import case, root
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import sys, base64, csv, json, subprocess
from pathlib import Path

folder = Path(sys.argv[1])
rows = list(csv.DictReader((root / "reads.csv").open()))


def check(j):
    p = subprocess.Popen(
        ["node", str(root / "parity.mjs")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    result = []
    for i in range(j, 1000, 6):
        _, d, label, style, colors = case(i)
        print(
            json.dumps(
                dict(
                    id=i,
                    data=d,
                    imprint=label.split("|"),
                    colors=colors,
                    background=style,
                )
            ),
            file=p.stdin,
            flush=True,
        )
        idx, v, ec, m, b64 = json.loads(p.stdout.readline())
        assert idx == i
        n = 17 + 4 * int(rows[i]["imver"])
        with Image.open(folder / f"{i}-I.png") as im:
            assert im.width == 4 * (n + 8)
            py = (
                im.crop((16, 16, im.width - 16, im.height - 16))
                .resize((n, n), Image.Resampling.NEAREST)
                .convert("RGBA")
                .tobytes()
            )
        result.append([i, v, ec, m, int(py == base64.b64decode(b64))])
    p.stdin.close()
    assert p.wait() == 0
    return result


with ThreadPoolExecutor(6) as pool, (root / "parity.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "version", "ec", "mask", "same_grid"])
    w.writerows(sorted(sum(pool.map(check, range(6)), [])))
