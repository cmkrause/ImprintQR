"""At one version smaller, can segmentation rescue the original EC level?"""

from trial import *

urls = {i: s for i, src, s in csv.reader(open("inputs.csv"))}


def test(r):
    i = r["id"]
    s = urls[i]
    v, e = int(r["v"]) - 1, r["ec"]
    imp = c.TextImprint(r["label"].split("|"), r["color"], r["style"])
    ov = c._make_text_overlay(
        tuple(c._text_bitmap(x) for x in imp.text), imp.colors, r["style"]
    )
    if v < 1 or max(ov.foreground.size) > 17 + 4 * v:
        return []
    segs = [
        ("byte", ((4, s),)),
        ("opt", optimal(s, v, (1, 2, 4))[1]),
        ("numeric", optimal(s, v, (1, 4))[1]),
    ]
    for j in range(1, 4):
        p = len(s) * j // 4
        segs.append(("split" + str(j), ((4, s[:p]), (4, s[p:]))))
    seen = set()
    results = []
    for name, seg in segs:
        if seg in seen:
            continue
        seen.add(seg)
        q = qrcode.QRCode(
            version=v,
            border=0,
            error_correction=getattr(qrcode.constants, "ERROR_CORRECT_" + e),
        )
        for m, x in seg:
            q.add_data(QRData(x.encode(), mode=m))
        pool = []
        for mask in range(8):
            try:
                q.makeImpl(False, mask)
            except c.DataOverflowError:
                break
            mat = c._candidate_matrix(q.modules, ov)
            spare, words = c.damage(q.modules, mat, v, e)
            if (
                spare < 1
                or min(c.damage(q.modules, mat, v, e, t)[0] for t in (96000, 160000))
                < 1
            ):
                continue
            pool.append((-spare, words, mask, mat))
        for neg, words, mask, mat in sorted(pool):
            if c._verified(mat, s, 16, 4, True, {}, mask):
                results.append((neg, words, len(seen), mask, name, mat))
                break
    if not results:
        return []
    neg, words, _, mask, name, mat = min(results)
    img = c._render(mat, 8, 4)
    return [
        i,
        r["art"],
        r["source"],
        v,
        e,
        name,
        mask,
        -neg,
        words,
        int(any(x[4] == "byte" for x in results)),
        read(c._render(mat, 4, 4), s),
        read(frame(img, 144), s),
        read(frame(img, 192), s),
    ]


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as pool:
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(
            "id art source v ec name mask spare words byte_pass clean w144 w192".split()
        )
        out.writerows(
            filter(
                bool,
                pool.map(
                    test,
                    [
                        r
                        for r in csv.DictReader(open("trial.csv"))
                        if r["name"] == "base"
                    ],
                ),
            )
        )
