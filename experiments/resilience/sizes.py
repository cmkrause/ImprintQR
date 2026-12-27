"""Small, lossless integer scales for candidate B and its plain control."""

from repeat import cases, matrix, winners, core, decode, zx, root, csv
from concurrent.futures import ProcessPoolExecutor


def test(i):
    m = winners[0][i]["B"]
    assert m == winners[1][i]["B"]
    d = cases[i]["data"]
    result = [i]
    for mask in (m, -1):
        mat = matrix(i, mask)
        images = [core._render(mat, s) for s in (1, 2, 3, 5, 10, 12)]
        result.extend(["".join(zx(im, d) for im in images), decode(images, d)])
    return result


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool, (root / "sizes.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "Bzx", "Bjs", "plainZX", "plainJS"])
        w.writerows(pool.map(test, range(216)))
