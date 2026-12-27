"""Inspect original exports without executing or rendering arbitrary markup."""

from io import BytesIO
import re

from PIL import Image
import zxingcpp


class DestinationMismatchError(ValueError):
    def __init__(self, decoded, stored):
        self.decoded, self.stored = decoded, stored
        super().__init__("Original QR destination differs from editable settings")


class UnverifiedDesignError(ValueError):
    def __init__(self, stored):
        self.stored = stored
        super().__init__(
            "Original QR could not be decoded. Review the stored destination before recovery."
        )


def svg_image(raw, *, native_size=False):
    # Accept exactly the grammar emitted by the two exporters.
    head = re.match(
        rb'<svg xmlns="http://www\.w3\.org/2000/svg" width="([1-9]\d{0,3})" height="\1" '
        rb'viewBox="0 0 ([1-9]\d{0,3}) \2" shape-rendering="crispEdges">'
        rb'(?:<metadata id="imprintqr">[A-Za-z0-9+/=]{1,90000}</metadata>)?'
        rb'<rect width="100%" height="100%" fill="white"/>',
        raw,
    )
    if not head:
        raise ValueError("Unsupported SVG structure")
    width, n = map(int, head.groups())
    if not 29 <= n <= width <= 8192 or width % n:
        raise ValueError("Invalid SVG dimensions")
    side = width if native_size else min(1536, max(n, min(8, 1536 // n) * n))
    if not native_size and n > 1536:
        raise ValueError("SVG grid too large for verification")
    image = Image.new("RGB", (n, n), "white")
    path = re.compile(rb'<path fill="#([a-f0-9]{6})" d="')
    cell = re.compile(rb"M(0|[1-9]\d{0,3}) (0|[1-9]\d{0,3})h1v1h-1z")
    pos = head.end()
    count = 0
    while match := path.match(raw, pos):
        color = tuple(bytes.fromhex(match[1].decode()))
        pos = match.end()
        while square := cell.match(raw, pos):
            x, y = map(int, square.groups())
            count += 1
            if max(x, y) >= n or count > 177**2:
                raise ValueError("Invalid SVG module")
            image.putpixel((x, y), color)
            pos = square.end()
        if not raw.startswith(b'"/>', pos):
            raise ValueError("Unsupported SVG path")
        pos += 3
    if raw[pos:] != b"</svg>":
        raise ValueError("Unsupported SVG structure")
    return image.resize((side, side), Image.Resampling.NEAREST)


def verify(raw, stored, allow_unverified):
    if raw.startswith(b"<svg "):
        image = svg_image(raw)
    else:
        with Image.open(BytesIO(raw), formats=["PNG"]) as source:
            if source.width != source.height or source.width > 8192 or source.mode != "RGB":
                raise ValueError("Unsupported PNG dimensions or format")
            source.load()
            image = source.copy()
    codes = zxingcpp.read_barcodes(image, formats=zxingcpp.BarcodeFormat.QRCode, text_mode=zxingcpp.TextMode.Plain)
    if len(codes) > 1:
        raise ValueError("Multiple QR codes in design")
    if codes:
        if codes[0].text != stored:
            raise DestinationMismatchError(codes[0].text, stored)
    elif not allow_unverified:
        raise UnverifiedDesignError(stored)
