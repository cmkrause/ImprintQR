"""Phase 3E.4a. Replay development outcomes against ideal binary damage."""

import csv, json
from pathlib import Path
from collections import Counter
from itertools import combinations
import qrcode
from qrcode import base, util
from imprintqr import core

root = Path(__file__).parent
reserved = {"alignment": set(), "other": set()}


class Probe(qrcode.QRCode):
    def map_data(self, data, mask_pattern):
        # Function patterns are already placed. Walk the remaining positions in transmission order.
        n = self.modules_count
        self.coords = []
        for stripe, right in enumerate(range(n - 1, 0, -2)):
            right -= int(right <= 6)
            for y in (range(n) if stripe % 2 else reversed(range(n))):
                for x in (right, right - 1):
                    if self.modules[y][x] is None:
                        self.coords.append((y, x))
        super().map_data(data, mask_pattern)
        unmask = util.mask_func(mask_pattern)
        bits = [int(self.modules[y][x]) ^ int(unmask(y, x)) for y, x in self.coords]
        assert 0 <= len(bits) - 8 * len(data) < 8 and not any(bits[8 * len(data) :])
        assert bits[: 8 * len(data)] == [
            (b >> k) & 1 for b in data for k in reversed(range(8))
        ]


def measure(c, r, overlay):
    v, m = int(r["version"]), int(r["mask"])
    ec = getattr(qrcode.constants, "ERROR_CORRECT_" + r["ec"])
    q = Probe(version=v, error_correction=ec, mask_pattern=m, border=0)
    q.add_data(util.QRData(c["data"].encode(), mode=util.MODE_8BIT_BYTE))
    q.make(fit=False)
    mat = core._candidate_matrix(q.modules, overlay)
    assert core._mask_penalty(mat) == int(r["penalty"])
    blocks = base.rs_blocks(v, ec)
    lengths = [b.data_count for b in blocks]
    parity = [b.total_count - b.data_count for b in blocks]
    owners = [
        i
        for sizes in (lengths, parity)
        for k in range(max(sizes))
        for i, size in enumerate(sizes)
        if k < size
    ]
    assert len(owners) == len(q.data_cache)
    # Reassemble original data block by block and check parity and interleaving.
    buf = util.BitBuffer()
    buf.buffer = [
        byte
        for i in range(len(blocks))
        for byte, owner in zip(q.data_cache[: sum(lengths)], owners)
        if i == owner
    ]
    assert util.create_bytes(buf, blocks) == q.data_cache
    flips = {
        (y, x)
        for y, row in enumerate(mat)
        for x, rgb in enumerate(row)
        if core._is_dark(rgb) != q.modules[y][x]
    }
    # Separate central alignment patterns from other reserved cells.
    centers = util.pattern_position(v)
    alignment = {
        (y, x)
        for y in centers
        for x in centers
        if (y, x) not in [(6, 6), (6, len(mat) - 7), (len(mat) - 7, 6)]
    }
    for y, x in flips.difference(q.coords):
        reserved[
            (
                "alignment"
                if any(max(abs(y - a), abs(x - b)) <= 2 for a, b in alignment)
                else "other"
            )
        ].add((r["id"], m))
    words = {
        k // 8 for k, pos in enumerate(q.coords[: 8 * len(owners)]) if pos in flips
    }
    hits = Counter(owners[w] for w in words)
    margins = [p // 2 - hits[i] for i, p in enumerate(parity)]
    return dict(
        modules=len(flips),
        function=len(flips.difference(q.coords)),
        remainder=len(flips.intersection(q.coords[8 * len(owners) :])),
        words=len(words),
        weakest=min(margins),
        reserve=sum(margins),
        margins=" ".join(map(str, margins)),
    )


def analyze(rows):
    for own, other in [("zx", "jsqr"), ("jsqr", "zx")]:
        groups = [[r for r in g if r[own][0] == "1"] for g in rows]
        print(own, "viable", sum(map(len, groups)))
        for metric, sign in [
            ("mask", 1),
            ("penalty", 1),
            ("modules", 1),
            ("words", 1),
            ("weakest", -1),
            ("reserve", -1),
        ]:

            def key(r):
                return sign * int(r[metric])

            def score(r):
                return r[other][1:].count("1")

            best = [[r for r in g if key(r) == min(map(key, g))] for g in groups]
            chosen = [g[0] for g in best]
            pairs = Counter(
                (key(a) - key(b)) * (score(b) - score(a)) > 0
                for g in groups
                for a, b in combinations(g, 2)
                if key(a) != key(b) and score(a) != score(b)
            )
            print(
                metric,
                "clean/scaled/fixed/total",
                sum(r[other][0] == "1" for r in chosen),
                sum(r[other][1:9].count("1") for r in chosen),
                sum(r[other][9:].count("1") for r in chosen),
                sum(map(score, chosen)),
                "ties",
                sum(len(g) > 1 for g in best),
                "mean over ties",
                round(sum(sum(map(score, g)) / len(g) for g in best), 2),
                "pairs",
                pairs[True],
                pairs.total(),
                "78",
                chosen[78]["mask"],
            )
        for low, high in [(-100, -1), (0, 0), (1, 2), (3, 100)]:
            subset = [r for g in groups for r in g if low <= r["weakest"] <= high]
            print(
                low,
                high,
                len(subset),
                sum(map(score, subset)),
                sum(r[other][0] == "1" for r in subset),
            )


if __name__ == "__main__":
    cases = list(map(json.loads, (root / "development.jsonl").read_text().splitlines()))
    with (root / "masks.csv").open() as f:
        masks = list(csv.DictReader(f))
    assert len(masks) == 8 * len(cases) == 1728
    groups = []
    for i, c in enumerate(cases):
        lines = c["imprint"]
        overlay = core._make_text_overlay(
            tuple(core._text_bitmap(t) for t in lines),
            core._normalize_colors(c["colors"], len(lines)),
            {"block": "box", "lines": "boxes", "outline": "outline"}[c["background"]],
        )
        g = masks[i * 8 : i * 8 + 8]
        for m, r in enumerate(g):
            assert int(r["id"]) == c["id"] == i and int(r["mask"]) == m
            r.update(measure(c, r, overlay))
        groups.append(g)
    with (root / "damage.csv").open("w") as f:
        w = csv.DictWriter(
            f,
            [
                "id",
                "mask",
                "modules",
                "function",
                "remainder",
                "words",
                "weakest",
                "reserve",
                "margins",
            ],
            extrasaction="ignore",
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(masks)
    print(
        "function/remainder",
        sum(r["function"] > 0 for r in masks),
        sum(r["remainder"] > 0 for r in masks),
    )
    print(
        "negative, clean",
        Counter((r["weakest"] < 0, r["zx"][0], r["jsqr"][0]) for r in masks),
    )
    print("reserved", {k: len(s) for k, s in reserved.items()})
    analyze(groups)
