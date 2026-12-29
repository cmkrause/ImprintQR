"""Experimental geometry only. No confidence score or camera prediction."""


def sizing(version, border=4, width=None, height=None):
    if (
        type(version) != int
        or not 1 <= version <= 40
        or type(border) != int
        or border < 4
    ):
        raise ValueError("invalid QR geometry")
    if height is not None and width is None:
        raise ValueError("missing width")
    for side in (width, height):
        if side is not None and (type(side) != int or not 1 <= side <= 2**53 - 1):
            raise ValueError("invalid dimension")
    n = 17 + 4 * version + 2 * border
    if n * 4 > 2**53 - 1:
        raise ValueError("unsafe integer")
    p = None if width is None else min(width, height or width) / n
    return dict(
        modules=n,
        target=4 * n,
        pitch=p,
        band=(
            "unknown"
            if p is None
            else "under3" if p < 3 else "under4" if p < 4 else "atTarget"
        ),
    )
