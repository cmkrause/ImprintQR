from pathlib import Path
import csv
from itertools import groupby


def rows(file):
    with Path(__file__).with_name(file + ".csv").open() as f:
        return list(csv.DictReader(f))


def summarize():
    a = rows("panel")
    b = rows("quirc")
    assert len(a) == len(b) == 216
    for r, s in zip(a, b):
        assert r["id"] == s["id"] and r["mode"] == s["mode"]
        r.update(s)
    keys = list(a[0])[2:]
    for key in keys:
        print(key, end=" ")
        for j in range(3):
            clean = "".join(r[key][:3] for r in a[j::3])
            stress = "".join(r[key][3:] for r in a[j::3])
            assert len(clean) == 216 and len(stress) == 1152
            print(
                clean.count("1"),
                stress.count("1"),
                clean.count("X"),
                stress.count("X"),
                end=" | ",
            )
        print()
    for j in range(3):
        print(
            a[j]["mode"],
            [sum(all(r[k][i] == "1" for k in keys) for r in a[j::3]) for i in range(3)],
            sum(all(r[k][:3] == "111" for k in keys) for r in a[j::3]),
        )
    for r in a:
        if r["id"] in ["32", "35"] and r["mode"] == "resilient":
            print(r["id"], [k + ":" + r[k][:3] for k in keys if r[k][:3] != "111"])
    for key, group in groupby(sorted(rows("diagnosis"), key=group_key), group_key):
        g = list(group)
        pool = [r for r in g if int(r["margin"]) >= 1]
        print(
            *key,
            len(g),
            len(pool),
            *[sum(r["scores"][j] == "1" for r in pool) for j in range(3)],
            sum(r["scores"] == "111" for r in pool)
        )


def group_key(r):
    return r["id"], int(r["version"]), r["ec"], r["variant"]


if __name__ == "__main__":
    summarize()


def verify():
    from diagnose import design, moved
    from panel import core, overlay, damage
    from extra import check
    from panel import read

    near = rows("nearby")
    assert len(near) == 8
    for r in near:
        c = design(int(r["id"]), int(r["replica"]))
        v, dx, dy, m = map(int, (r["version"], r["dx"], r["dy"], r["mask"]))
        raw = core._encode(c["data"], v, "L", m, "byte")
        ov = overlay(c)
        grid = moved(raw, ov, dy, dx)
        assert moved(raw, ov, 0) == core._candidate_matrix(raw, ov)
        w, h = ov.foreground.size
        x0, y0 = (len(grid) - w) // 2 + dx, (len(grid) - h) // 2 + dy
        for y in range(h):
            for x in range(w):
                pixel = grid[y0 + y][x0 + x]
                if ov.foreground.getpixel((x, y)):
                    assert pixel == ov.colors.getpixel((x, y))
                elif ov.white_area.getpixel((x, y)):
                    assert pixel == (255, 255, 255)
                else:
                    assert pixel == core._candidate_matrix(raw, None)[y0 + y][x0 + x]
        assert damage(raw, grid, v, "L") == (int(r["margin"]), int(r["words"]))
        assert int(r["margin"]) >= 1
        for scale in (4, 8, 16):
            im = core._render(grid, scale)
            assert read(im, c["data"]) + check(im, c["data"]) == "1" * 12
    for label, group in [
        (
            "baseline",
            [
                r
                for r in rows("alternatives")
                if r["version"] in ("7", "11") and r["dy"] == "0"
            ],
        ),
        ("growth", [r for r in rows("alternatives") if r["version"] == "14"]),
        ("near", near),
    ]:
        assert len(group) == 8
        scores = [s for r in group for s in list(r.values())[-12:]]
        print(
            label,
            sum(s[:3].count("1") for s in scores),
            sum(s[3:].count("1") for s in scores),
            [
                sum(list(r.values())[-12 + j][3:].count("1") for r in group)
                for j in range(12)
            ],
        )


if __name__ == "__main__":
    verify()
