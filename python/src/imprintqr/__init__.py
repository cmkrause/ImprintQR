from .verification import DestinationMismatchError, UnverifiedDesignError
import qrcode as _qrcode

from .core import (
    QRResult,
    generate,
    TextImprint,
    Imprint,
    load,
    InvalidOptionError,
    InvalidImprintError,
    UnsupportedGlyphError,
    ConstraintError,
    CapacityError,
    GenerationError,
)

__all__ = [
    "DestinationMismatchError", "UnverifiedDesignError",
    "QRResult",
    "generate",
    "make",
    "TextImprint",
    "Imprint",
    "load",
    "InvalidOptionError",
    "InvalidImprintError",
    "UnsupportedGlyphError",
    "ConstraintError",
    "CapacityError",
    "GenerationError",
]


def make(data=None, *, imprint=None, **options):
    """Delegate ordinary calls to qrcode.make or return a lettered Pillow image."""
    if imprint is None:
        return _qrcode.make(data, **options)

    scale = options.pop("box_size", 16)
    border = options.pop("border", 4)
    unsupported = options.keys() - {
        "colors",
        "background",
        "encoding",
        "profile",
        "min_version",
        "max_version",
        "min_error_correction",
    }
    if unsupported:
        raise TypeError(f"Unsupported with lettering: {', '.join(sorted(unsupported))}")
    result = generate(data, imprint, **options)
    if (scale, border) == (result.scale, result.border) and type(scale) is type(border) is int:
        return result.image
    return result.render(scale=scale, border=border)
