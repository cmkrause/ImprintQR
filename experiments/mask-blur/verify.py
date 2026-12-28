"""Check native generation parity and fixture rendering before inspecting SDK reads."""

from study import root, case, sample_ids, pictures, shift, blur, core, grid
from sweep import samples
import csv, base64, json, subprocess
from concurrent.futures import ProcessPoolExecutor


def check(shard):
    rows = []
    with subprocess.Popen(
        ["node", str(root.parent / "paired/parity.mjs")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as p:
        for i, group in list(sample_ids())[shard::3]:
            family, data, label, style, colors = case(i)
            print(
                json.dumps(
                    dict(
                        id=i,
                        data=data,
                        imprint=label.split("|"),
                        colors=colors,
                        background=style,
                    )
                ),
                file=p.stdin,
                flush=True,
            )
            row, d, imgs = pictures(i)
            v, e, m = row[5:8]
            idx, jv, je, jm, rgba = json.loads(p.stdout.readline())
            assert i == idx
            matrix, _ = grid(i, v, e, m)
            assert core._render(matrix, 8).tobytes() == imgs[0].tobytes()
            same = (v, e, m, core._render(matrix, 1, 0).convert("RGBA").tobytes()) == (
                jv,
                je,
                jm,
                base64.b64decode(rgba),
            )
            for src in imgs:
                reference = next(
                    im for j, im in enumerate(samples(src, 930000 + i)) if j == 9
                )
                assert (
                    reference.tobytes() == blur(src, 144, shift(i, src.width)).tobytes()
                )
            rows.append(
                [
                    i,
                    group,
                    len(data),
                    style,
                    len(colors),
                    v,
                    e,
                    m,
                    jv,
                    je,
                    jm,
                    int(same),
                ]
            )
        p.stdin.close()
        assert p.wait() == 0
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool, (root / "cases.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "id group bytes style lines version ec mask js_v js_ec js_mask same".split()
        )
        w.writerows(sorted(sum(pool.map(check, range(3)), [])))
