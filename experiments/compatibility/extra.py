import quirc
from panel import core, matrix, history, cases, root, samples, csv


def check(im, d):
    vals = [x.payload for _, x in quirc.decode(im.convert("L"))]
    return "1" if vals == [d.encode()] else "X" if vals else "0"


if __name__ == "__main__":
    with (root / "quirc.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "mode", "quirc"])
        for i, c in enumerate(cases):
            for mode in ("resilient", "fast", "plain"):
                r = history[i, "resilient" if mode == "plain" else mode]
                mat = matrix(
                    c, int(r["version"]), r["ec"], int(r["mask"]), mode == "plain"
                )
                ims = [core._render(mat, s) for s in (4, 8, 16)]
                w.writerow(
                    [
                        i,
                        mode,
                        "".join(
                            check(im, c["data"])
                            for im in [*ims, *samples(ims[1], 70000 + i)]
                        ),
                    ]
                )
