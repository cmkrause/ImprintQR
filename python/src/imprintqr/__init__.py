import qrcode as _qrcode

from .core import QRResult, generate

__all__ = ["QRResult", "generate", "make"]


def make(data=None, *, text=None, **options):
    """Delegate ordinary calls to qrcode.make or return a lettered Pillow image."""
    if text is None:
        return _qrcode.make(data, **options)

    scale = options.pop("box_size", 16)
    border = options.pop("border", 4)
    unsupported = options.keys() - {"colors", "background", "encoding", "profile"}
    if unsupported:
        raise TypeError(f"Unsupported with lettering: {', '.join(sorted(unsupported))}")
    result = generate(data, text, **options)
    if (scale, border) == (result.scale, result.border) and type(scale) is type(border) is int:
        return result.image
    return result.render(scale=scale, border=border)
