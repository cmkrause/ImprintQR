"""Compare rules without reading the mobile outcomes."""

from study import root, grid, core, sample_ids, pictures, blur, case
from concurrent.futures import ProcessPoolExecutor
from scoring import _mask_penalty
from imprintqr.damage import layout
import numpy as np
import csv, subprocess, json, base64
from time import perf_counter


def blend_cost(matrix, raw, v, e):
    gray = np.array(matrix) @ np.array([299, 587, 114])
    binary = gray < 128000
    edges = sum(np.count_nonzero(np.diff(binary, axis=k)) for k in (0, 1))
    positions, owners, blocks, budget = layout(v, e)
    indices = tuple(np.asarray(positions[: 8 * len(owners)]).T)
    source = np.asarray(raw, dtype=bool)[indices]
    cost = 0
    for w in (3, 4):
        a = np.pad(gray, 1, constant_values=255000)
        b = a[:-2] + w * a[1:-1] + a[2:]
        c = (b[:, :-2] + w * b[:, 1:-1] + b[:, 2:])[indices]
        for threshold in (112000, 128000, 144000):
            hits = ((c < threshold * (w + 2) ** 2) != source).reshape(-1, 8).any(axis=1)
            cost += (
                int(np.bincount(np.asarray(owners)[hits], minlength=blocks).max())
                - budget
            )
    return edges, cost


def worker(shard):
    result = []
    with subprocess.Popen(
        ["node", str(root.parent / "mobile/validate.mjs")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as node:

        def test(im):
            img = base64.b64encode(im.convert("RGBA").tobytes()).decode()
            print(json.dumps([im.width, img, data]), file=node.stdin, flush=True)
            return int(core._decodes_exactly(im, data)), int(node.stdout.readline())

        for i, group in list(sample_ids())[shard::5]:
            row, data, imgs = pictures(i)
            v, e, current, spare = row[5:9]
            for m in range(8):
                g, _ = grid(i, v, e, m)
                raw = core._encode(data, v, e, m, "byte")
                a, b, c = [
                    core.damage(raw, g, v, e, t) for t in (96000, 128000, 160000)
                ]
                good = min(a[0], b[0], c[0]) > 0 and b[0] >= spare
                if good:
                    good = all(
                        test(core._render(g, s)) == (1, 1)
                        for s in (3, 4, 5, 6, 8, 10, 12, 16)
                    )
                base = [
                    i,
                    group,
                    v,
                    e,
                    current,
                    m,
                    b[0],
                    b[1],
                    min(a[0], b[0], c[0]),
                    int(good),
                ]
                if not good:
                    result.append(base + [""] * 6)
                    continue
                t = perf_counter()
                penalty = _mask_penalty(g)
                edges, cost = blend_cost(g, raw, v, e)
                t1 = perf_counter()
                src = core._render(g, 8)
                score = sum(
                    sum(test(blur(src, 144, xy)))
                    for xy in [
                        (0, 0),
                        (0.45, 0.45),
                        (-0.45, 0.45),
                        (0.45, -0.45),
                        (-0.45, -0.45),
                    ]
                )
                result.append(
                    base
                    + [
                        penalty,
                        edges,
                        cost,
                        10 - score,
                        round((t1 - t) * 1000, 2),
                        round((perf_counter() - t1) * 1000, 2),
                    ]
                )
            assert any(r[9] for r in result[-8:] if r[4] == r[5]), i
        node.stdin.close()
        assert node.wait() == 0
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as pool, (root / "scores.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "id group version ec current mask spare words worst eligible penalty edges blend misses structural_ms scans_ms".split()
        )
        w.writerows(sorted(sum(pool.map(worker, range(5)), [])))
