"""Replay only previously observed mismatches and matched controls."""

from pathlib import Path
import sys, subprocess, csv, base64, json

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "compatibility"))
from panel import cases, history, matrix, core, samples


def images(i, mode):
    c = cases[i]
    r = history[i, "resilient" if mode == "plain" else mode]
    mat = matrix(c, int(r["version"]), r["ec"], int(r["mask"]), mode == "plain")
    ims = [core._render(mat, s) for s in (4, 8, 16)]
    yield from ims
    yield from samples(ims[1], 70000 + i)


def audit():
    with subprocess.Popen(
        ["node", "build/compat/trace.mjs"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as node, (root / "trace.csv").open("w") as f, (
        root.parent / "compatibility/panel.csv"
    ).open() as old:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "id mode index reader original replay length changes first sample forcedUTF8".split()
        )
        for r in csv.DictReader(old):
            i = int(r["id"])
            d = cases[i]["data"]
            if "X" not in r["reader"] + r["nuintun"] and i != 5:
                continue
            for j, im in enumerate(images(i, r["mode"])):
                for name in ["reader", "nuintun"]:
                    oldscore = r[name][j]
                    if oldscore != "X" and not (i == 5 and j < 3 and name == "reader"):
                        continue
                    print(
                        json.dumps(
                            [
                                name,
                                d,
                                base64.b64encode(im.convert("RGBA").tobytes()).decode(),
                            ]
                        ),
                        file=node.stdin,
                        flush=True,
                    )
                    result = json.loads(node.stdout.readline())
                    result[4] = json.dumps(result[4], ensure_ascii=True)
                    w.writerow([i, r["mode"], j, name, oldscore, *result])
        node.stdin.close()


if __name__ == "__main__":
    audit()
