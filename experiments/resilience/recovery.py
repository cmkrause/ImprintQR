"""Diagnostic only. Check next larger H grids at unchanged pixels per module."""

from repeat import core, cases, rows, root, csv, winners, zx, decode


def inspect(i):
    c = cases[i]
    d = c["data"]
    lines = c["imprint"]
    overlay = core._make_text_overlay(
        tuple(core._text_bitmap(t) for t in lines),
        core._normalize_colors(c["colors"], len(lines)),
        {"block": "box", "lines": "boxes", "outline": "outline"}[c["background"]],
    )
    v = int(rows[i * 8]["version"])
    for version in (v + 1, v + 2):
        viable = []
        for m in range(8):
            mat = core._candidate_matrix(
                core._encode(d, version, "H", m, "byte"), overlay
            )
            images = [core._render(mat, s) for s in (3, 4, 5, 6, 8, 10, 12, 16)]
            if (
                all(zx(im, d) == "1" for im in images)
                and decode(images, d) == "11111111"
            ):
                viable.append(m)
        print(i, version, viable)
        if viable:
            return


if __name__ == "__main__":
    with (root / "repeat.csv").open() as f:
        ids = {
            int(r["id"])
            for r in csv.DictReader(f)
            if int(r["mask"]) == winners[0][int(r["id"])]["B"]
            and "0" in (r["zxBasic"] + r["jsBasic"])
        }
    with (root / "sizes.csv").open() as f:
        ids.update(
            int(r["id"])
            for r in csv.DictReader(f)
            if "0" in (r["Bjs"][2:] + r["Bzx"][2:])
        )
    for i in sorted(ids):
        inspect(i)
