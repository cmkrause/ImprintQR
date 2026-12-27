from pathlib import Path
import base64, csv, json, random, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "destinations"))
from probe import (
    encode,
    base,
    constants,
    core,
    damage,
    overlay,
    cases,
    read,
    check,
    samples,
    names,
)
import zxingcpp


def fixture(i):
    if i == 47:
        return cases[i], 11, "L"
    rng = random.Random(50187 + i)
    text = [["MAP"], ["LAB", "07"], ["N", "E", "W"]][i // 12]
    group = (i // 2) % 3
    suffix = (
        [
            "café",
            "東京",
            "e\u0301cole",
            "🌋",
            "مرحبا",
            "हवा",
            "Αθήνα",
            "서울",
            "Привет",
        ][i // 2 % 9]
        if i % 2
        else "route"
    )
    data = (
        "https://study.example.org/"
        + suffix
        + "?q="
        + "".join(
            rng.choices("abcdefghijkmnpqrstuvwxyz23456789", k=[12, 76, 155][group])
        )
    )
    return (
        dict(
            data=data,
            imprint=text,
            colors=[["#000000", "#146048", "#242b44"][i % 3]] * len(text),
            background=["outline", "lines", "block"][(i // 6 + i) % 3],
        ),
        [5, 8, 11][group],
        "M",
    )


node = None


def compare(c, v, ec, m, eci, mat, margin, words, scales):
    global node
    if node is None:
        node = subprocess.Popen(
            ["node", "build/centered.mjs"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
    print(
        json.dumps(dict(c=c, v=v, ec=ec, m=m, eci=eci, scales=scales)),
        file=node.stdin,
        flush=True,
    )
    a, b, p, exact = json.loads(node.stdout.readline())
    assert (a, b) == (margin, words) and base64.b64decode(p) == core._render(
        mat, 1, 0
    ).convert("RGBA").tobytes(), (
        v,
        m,
        ec,
        eci,
        a,
        b,
        margin,
        words,
        sum(
            x != y
            for x, y in zip(
                base64.b64decode(p), core._render(mat, 1, 0).convert("RGBA").tobytes()
            )
        ),
    )
    return exact


def run(i):
    c, start, ec = fixture(i)
    d = c["data"]
    ov = overlay(c)
    cache = {}
    pool = {}
    counts = [0]

    def candidates(v, e):
        if (v, e) in pool:
            return pool[v, e]
        choices = []
        cap = (
            sum(
                b.data_count
                for b in base.rs_blocks(v, getattr(constants, "ERROR_CORRECT_" + ec))
            )
            * 8
        )
        if 4 + (8 if v < 10 else 16) + 8 * len(d.encode()) + 12 * e <= cap:
            for m in range(8):
                raw = encode(d, v, ec, m, e)
                mat = core._candidate_matrix(raw, ov)
                if mat is None:
                    continue
                margin, words = damage(raw, mat, v, ec)
                compare(c, v, ec, m, e, mat, margin, words, [])
                counts[0] += 1
                if margin >= 1:
                    choices.append((-margin, words, m, mat))
        pool[v, e] = sorted(choices)
        return pool[v, e]

    def assess(v, e, q):
        neg, w, m, mat = q
        key = v, e, m
        if key not in cache:
            ims = [core._render(mat, s) for s in (4, 8, 16)]
            clean = [read(im, d) + check(im, d) for im in ims]
            cache[key] = [clean, ims, None]
        clean, ims, full = cache[key]
        return all(s[0] + s[6] == "11" for s in clean), all(
            s[:5] + s[6] == "111111" for s in clean
        )

    def choose(e, retry):
        for v in range(start, start + 4):
            first = None
            for q in candidates(v, e):
                primary, passed = assess(v, e, q)
                if primary:
                    if passed or not retry:
                        return v, q, passed
                    if first is None:
                        first = (v, q, False)
            if first:
                return first

    rows = []
    for arm in ["implicit", "eci", "retry"]:
        e = arm != "implicit" and not d.isascii()
        result = choose(e, arm == "retry")
        if not result:
            rows.append([i, arm, "refused", *([""] * 18)])
            continue
        v, q, passed = result
        neg, w, m, mat = q
        record = cache[v, e, m]
        if record[2] is None:
            scales = list(range(3, 17))
            js = compare(c, v, ec, m, e, mat, -neg, w, scales)
            cpp = []
            for s in scales:
                val = zxingcpp.read_barcode(
                    core._render(mat, s), text_mode=zxingcpp.TextMode.Plain
                )
                cpp.append(bool(val and val.text == d and val.bytes == d.encode()))
            scores = record[0] + [
                read(im, d) + check(im, d) for im in samples(record[1][1], 95000 + i)
            ]
            record[2] = [sum(js), sum(cpp), *map("".join, zip(*scores))]
        rows.append([i, arm, v, m, -neg, w, int(passed), *record[2]])
    return [row + [counts[0]] for row in rows]


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as workers, (root / "results.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "id",
                "arm",
                "version",
                "mask",
                "reserve",
                "words",
                "screen",
                "js14",
                "cpp14",
                *names,
                "quirc",
                "grids",
            ]
        )
        for batch in workers.map(run, [47, *range(36)]):
            writer.writerows(batch)
            f.flush()
