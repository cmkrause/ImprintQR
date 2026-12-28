"""Map a QR data stream back to its interleaved error-correction blocks."""

from functools import lru_cache

import qrcode
from qrcode import base, constants


class _Layout(qrcode.QRCode):
    def map_data(self, data, mask_pattern):
        # The encoder has filled the function patterns but no payload bits yet.
        n = self.modules_count
        self.positions = []
        for stripe, right in enumerate(range(n - 1, 0, -2)):
            if right <= 6:
                right -= 1
            for y in (range(n) if stripe % 2 else reversed(range(n))):
                for x in (right, right - 1):
                    if self.modules[y][x] is None:
                        self.positions.append((y, x))


@lru_cache(maxsize=16)
def layout(version, level):
    ec = getattr(constants, "ERROR_CORRECT_" + level)
    template = _Layout(version=version, error_correction=ec, mask_pattern=0)
    template.make(fit=False)
    blocks = base.rs_blocks(version, ec)
    parity = blocks[0].total_count - blocks[0].data_count
    lengths = [b.data_count for b in blocks]
    owners = [
        i for k in range(max(lengths)) for i, size in enumerate(lengths) if k < size
    ]
    owners.extend(list(range(len(blocks))) * parity)
    if not 0 <= len(template.positions) - 8 * len(owners) < 8:
        raise RuntimeError("Unexpected QR layout")
    return template.positions, owners, len(blocks), parity // 2


def damage(raw, matrix, version, level, threshold=128000):
    positions, owners, count, budget = layout(version, level)
    hits = [0] * count
    last = -1
    for index, (y, x) in enumerate(positions[: len(owners) * 8]):
        r, g, b = matrix[y][x]
        if (299 * r + 587 * g + 114 * b < threshold) != bool(raw[y][x]):
            word = index // 8
            if word != last:
                hits[owners[word]] += 1
                last = word
    return budget - max(hits), sum(hits)
