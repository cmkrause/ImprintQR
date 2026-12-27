"""Paired diagnostic on designs changed by requiring one or two spare words."""

from strict_report import pick, cases, key
from strict import core, load, root, csv, ProcessPoolExecutor, zx, decode
from sweep import samples


def run(pair):
    out = []
    for limit, r in pair:
        i = int(r["id"])
        c = cases[i]
        ink = core.TextImprint(c["imprint"], c["colors"], c["background"])
        overlay = core._make_text_overlay(
            tuple(core._text_bitmap(t) for t in ink.text),
            ink.colors,
            {"block": "box", "lines": "boxes", "outline": "outline"}[ink.background],
        )
        mat = core._candidate_matrix(
            core._encode(c["data"], int(r["version"]), r["ec"], int(r["mask"]), "byte"),
            overlay,
        )
        src = core._render(mat, 8)
        for offset in (10000, 20000, 30000):
            images = list(samples(src, i + offset))
            out.append(
                [
                    i,
                    limit,
                    offset,
                    "".join(zx(im, c["data"]) for im in images),
                    decode(images, c["data"]),
                ]
            )
    return out


if __name__ == "__main__":
    from repeat import winners

    rows = load("strict.csv")
    groups = [[r for r in rows if int(r["id"]) == i] for i in range(216)]
    pairs = [[(l, pick(g, l)) for l in range(3)] for g in groups]
    with ProcessPoolExecutor(6) as pool, (root / "strict-stress.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "reserve", "offset", "zx", "js"])
        for g in pool.map(
            run,
            [
                p
                for p in pairs
                if key(p[0][1]) != key(p[2][1])
                or int(p[0][1]["growth"])
                or int(p[0][1]["mask"]) != winners[0][int(p[0][1]["id"])]["B"]
            ],
        ):
            w.writerows(g)
