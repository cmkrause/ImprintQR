"""Fixed artwork and correction level, varying version and mask."""

from pathlib import Path
import sys, csv

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "alignment"))
from probes import rows, case, core, render


def targets():
    with (root.parent / "alignment/pairs.csv").open() as f:
        prior = {
            r["key"]: r["full"]
            for r in csv.DictReader(f)
            if r["condition"] == "native" and r["sdk"] == "mlkit"
        }
    used = set()
    for k, s in prior.items():
        if s != "0":
            continue
        yield k
        candidates = [
            t
            for t in prior
            if prior[t] == "1"
            and t not in used
            and rows[t]["version"] == rows[k]["version"]
        ]
        match = min(candidates, key=lambda t: rows[t]["ec"] != rows[k]["ec"])
        used.add(match)
        yield match


def variants(k, v):
    r = rows[k]
    _, data, label, style, colors = case(int(r["id"]))
    overlay = core._make_text_overlay(
        tuple(map(core._text_bitmap, label.split("|"))),
        core._normalize_colors(colors, len(colors)),
        style,
    )
    e = r["ec"]
    try:
        for m, raw in enumerate(core._masks(data, v, e, "byte")):
            g = core._candidate_matrix(raw, overlay)
            if g is None:
                continue
            margin, words = core.damage(raw, g, v, e)
            low = min(core.damage(raw, g, v, e, t)[0] for t in (96000, 128000, 160000))
            yield m, g, data, margin, words, low
    except core.DataOverflowError:
        return


def pictures(k, v, g):
    r = dict(rows[k], modules=25 + 4 * v)
    im = render(g, r, "native")
    for a in (0, 90, 180, 270):
        yield str(a), im.rotate(a)
    for t in ("moderate", "strong"):
        yield t, render(g, r, t)
    yield "fixed", render(g, rows[k], "strong")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "cases.tsv").open("w") as f:
        for k in targets():
            base = int(rows[k]["version"])
            for v in (base, base - 1, base + 1):
                for m, g, data, *_ in variants(k, v):
                    for t, im in pictures(k, v, g):
                        if t == "fixed" and v == base:
                            continue
                        name = f"{k}-{v}-{m}-{t}.png"
                        im.save(folder / name)
                        print(name, data, sep="\t", file=f)
