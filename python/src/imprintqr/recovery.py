"""Bounded segmentation for ASCII data at a constrained QR version."""
from qrcode.util import length_in_bits

_ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"


def _optimal(data, version, modes):
    # Equal mode and group phase imply identical future bit costs. Keep
    # the cheapest prefix, breaking ties by segment count then mode/end.
    states = {(0, 0): (0, 0, ())}
    increments = {1: (4, 3, 3), 2: (6, 5), 4: (8,)}
    for end, ch in enumerate(data, 1):
        nxt = {}
        for mode in modes:
            if mode == 1 and not ch.isdigit() or mode == 2 and ch not in _ALNUM:
                continue
            costs = increments[mode]
            for (last, phase), (bits, count, path) in states.items():
                if last == mode:
                    candidate = (bits + costs[phase], count, path[:-1] + ((mode, end),))
                    key = (mode, (phase + 1) % len(costs))
                else:
                    header = 4 + length_in_bits(mode, version)
                    candidate = (bits + header + costs[0], count + 1, path + ((mode, end),))
                    key = (mode, 1 % len(costs))
                if key not in nxt or candidate < nxt[key]:
                    nxt[key] = candidate
        states = nxt
    return min(states.values())[2]


def alternatives(data, version):
    n = len(data)
    seen = {((4, n),)}
    paths = [_optimal(data, version, modes) for modes in ((1, 2, 4), (1, 4))]
    paths.extend(((4, n * i // 4), (4, n)) for i in (1, 2, 3))
    for path in paths:
        if path in seen or not path[0][1]:
            continue
        seen.add(path)
        yield [(mode, data[path[i-1][1] if i else 0:end]) for i, (mode, end) in enumerate(path)]
