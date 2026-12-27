"""Generate QR symbols with independently readable lettering."""

from __future__ import annotations

import base64
import json
import re
from PIL.PngImagePlugin import PngInfo

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Sequence


import qrcode
from qrcode.util import QRData, MODE_8BIT_BYTE
from qrcode.exceptions import DataOverflowError
import segno
import zxingcpp
from .damage import damage
from PIL import Image, ImageColor, ImageFilter

_EC_LEVELS = ("H", "Q", "M", "L")

# Each profile approximates a progressively more difficult camera/print sample.
# The score is deliberately deterministic so regenerating from a CSV selects the
# same mask. Values are (pixels per module, Gaussian blur radius, rotation).
_RESILIENCE_PROFILES = (
    (5, 0.30, 0.25),
    (4, 0.45, -0.40),
    (3, 0.60, 0.65),
    (2, 0.20, -0.35),
    (2, 0.50, 0.70),
    (2, 0.70, -0.80),
)


ALGORITHM_VERSION = "0.6"


class InvalidOptionError(ValueError):
    pass


class InvalidImprintError(ValueError):
    pass


class UnsupportedGlyphError(InvalidImprintError):
    pass


class ConstraintError(ValueError):
    pass


class CapacityError(ValueError):
    pass


class GenerationError(RuntimeError):
    pass


@dataclass(frozen=True)
class TextImprint:
    @property
    def font_version(self):
        return _font_version()

    text: str | list[str] | tuple[str, ...]
    colors: str | Sequence = "#000000"
    background: str = "block"

    def __post_init__(self):
        if self.background not in ("block", "lines", "outline"):
            raise InvalidOptionError("Invalid imprint background")
        try:
            lines = _normalize_lines(list(self.text) if isinstance(self.text, tuple) else self.text)
            if len(lines) > 177 or any(len(line) > 177 for line in lines):
                raise InvalidImprintError("Imprint exceeds QR dimensions")
            colors = _normalize_colors(self.colors, len(lines))
        except ValueError as exc:
            raise InvalidImprintError(str(exc)) from exc
        object.__setattr__(self, "text", lines)
        object.__setattr__(self, "colors", colors)


Imprint = TextImprint


def _size(scale, border, n=177):
    if (
        type(scale) != int
        or type(border) != int
        or scale < 1
        or border < 4
        or (n + 2 * border) * scale > 8192
    ):
        raise InvalidOptionError(
            "Use integer scale >= 1, border >= 4 and at most 8192 pixels per side"
        )


@dataclass(frozen=True)
class Diagnostics:
    valid_masks: int
    resilience_score: int | None
    weakest_margin: int | None = None
    damaged_codewords: int = 0


@dataclass(frozen=True)
class QRResult:
    matrix: tuple
    data: str
    imprint: Imprint | None
    version: int
    error_correction: str
    mask: int
    attempts: int
    encoding: str
    min_version: int
    max_version: int
    min_error_correction: str
    diagnostics: Diagnostics
    scale: int = 16
    border: int = 4
    algorithm_version: str = ALGORITHM_VERSION

    @property
    def module_count(self):
        return len(self.matrix)

    @property
    def image(self):
        return self.render()

    def display(self):
        from IPython.display import display

        return display(self.image)

    def render(self, scale=None, border=None):
        scale = self.scale if scale is None else scale
        border = self.border if border is None else border
        _size(scale, border, self.module_count)
        image = _render(self.matrix, scale, border)
        if not _decodes_exactly(image, self.data):
            raise GenerationError("Cannot verify the requested output size")
        return image

    def regenerate(self, **changes):
        options = {
            k: getattr(self, k)
            for k in (
                "data",
                "imprint",
                "encoding",
                "min_version",
                "max_version",
                "min_error_correction",
            )
        }
        if (
            self.imprint
            and changes.get("imprint", self.imprint) is not None
            and not isinstance(changes.get("imprint"), TextImprint)
        ):
            options.update(
                imprint=self.imprint.text,
                colors=list(self.imprint.colors),
                background=self.imprint.background,
            )
        return generate(**{**options, "scale": self.scale, "border": self.border, **changes})

    def _settings(self, scale, border):
        i = self.imprint
        imprint = (
            None
            if not i
            else dict(
                type="text",
                font="Tiny5",
                fontVersion=self.imprint.font_version,
                text=i.text,
                colors=["#%02x%02x%02x" % c for c in i.colors],
                background=i.background,
            )
        )
        return json.dumps(
            dict(
                format="imprintqr",
                formatVersion=2,
                algorithmVersion=self.algorithm_version,
                data=self.data,
                imprint=imprint,
                encoding=self.encoding,
                minVersion=self.min_version,
                maxVersion=self.max_version,
                minErrorCorrection=self.min_error_correction,
                scale=scale,
                border=border,
            ),
            separators=(",", ":"),
            ensure_ascii=False,
        )

    def to_png(self, *, scale=None, border=None, metadata=True):
        from io import BytesIO

        out = BytesIO()
        scale = self.scale if scale is None else scale
        border = self.border if border is None else border
        _size(scale, border, self.module_count)
        image = _render(self.matrix, scale, border)
        info = PngInfo()
        if metadata:
            info.add_itxt("ImprintQR", self._settings(scale or self.scale, border or self.border))
        image.save(out, "PNG", pnginfo=info)
        image.close()
        out.seek(0)
        with Image.open(out) as saved:
            if not _decodes_exactly(saved, self.data):
                raise GenerationError("Cannot verify the exported PNG destination")
        return out.getvalue()

    def to_svg(self, *, scale=None, border=None, metadata=True):
        scale = self.scale if scale is None else scale
        border = self.border if border is None else border
        _size(scale, border, self.module_count)
        n = self.module_count + 2 * border
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{n*scale}" height="{n*scale}" viewBox="0 0 {n} {n}" shape-rendering="crispEdges">'
        ]
        if metadata:
            encoded = base64.b64encode(self._settings(scale, border).encode()).decode()
            parts.append(f'<metadata id="imprintqr">{encoded}</metadata>')
        parts.append('<rect width="100%" height="100%" fill="white"/>')
        paths = {}
        for y, row in enumerate(self.matrix, border):
            for x, c in enumerate(row, border):
                if c != (255, 255, 255):
                    paths.setdefault(c, []).append(f"M{x} {y}h1v1h-1z")
        for color, commands in paths.items():
            parts.append('<path fill="#%02x%02x%02x" d="' % color + "".join(commands) + '"/>')
        from .verification import svg_image

        xml = "".join(parts) + "</svg>"
        if not _decodes_exactly(svg_image(xml.encode(), native_size=True), self.data):
            raise GenerationError("Cannot verify the exported SVG destination")
        return xml

    def save(self, path, **options):
        dest = Path(path)
        if dest.suffix.lower() == ".svg":
            dest.write_text(self.to_svg(**options), encoding="utf8")
        elif dest.suffix.lower() == ".png":
            dest.write_bytes(self.to_png(**options))
        else:
            raise InvalidOptionError("Choose PNG or SVG")


def load(path, *, allow_unverified=False):
    """Read editable settings and generate a new validated symbol locally."""
    import zlib
    from .verification import verify

    with Path(path).open("rb") as stream:
        raw = stream.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024:
        raise InvalidOptionError("File exceeds 16 MiB")
    settings = []
    prefix = b"ImprintQR" + bytes(5)
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        types = []
        pos = 8
        while pos + 12 <= len(raw):
            end = pos + 8 + int.from_bytes(raw[pos : pos + 4], "big")
            chunk = raw[pos + 4 : end]
            if end + 4 > len(raw) or zlib.crc32(chunk) != int.from_bytes(raw[end : end + 4], "big"):
                raise InvalidOptionError("Corrupt PNG")
            kind = chunk[:4]
            if kind not in (b"IHDR", b"IDAT", b"IEND", b"iTXt") or len(types) >= 4096:
                raise InvalidOptionError("Unsupported PNG structure")
            types.append(kind)
            if kind == b"IHDR" and (len(chunk) != 17 or chunk[12:] != bytes([8,2,0,0,0])):
                raise InvalidOptionError("Unsupported PNG format")
            if chunk.startswith(b"iTXt" + prefix):
                settings.append(chunk[4 + len(prefix) :])
            pos = end + 4
            if chunk == b"IEND":
                break
        if pos != len(raw) or not re.fullmatch(b"IHDR(?:iTXt)?(?:IDAT)+IEND", b"".join(types)):
            raise InvalidOptionError("Incomplete or unsupported PNG")
    elif raw.startswith(b"<svg "):
        settings = [
            base64.b64decode(s, validate=True)
            for s in re.findall(
                rb'<metadata id="imprintqr">([A-Za-z0-9+/=]{1,90000})</metadata>', raw
            )
        ]
    if len(settings) != 1 or len(settings[0]) > 65536:
        raise InvalidOptionError("Missing or invalid ImprintQR settings")
    try:
        s = json.loads(settings[0])
        if not isinstance(s, dict) or type(s.get("imprint")) not in (dict, type(None)):
            raise InvalidOptionError("Invalid imprint")
        if s["format"] != "imprintqr" or type(s["formatVersion"]) is not int or s["formatVersion"] not in (1, 2):
            raise InvalidOptionError("Unsupported design format")
        i = s["imprint"]
        if i is not None:
            if i["type"] != "text" or i["font"] != "Tiny5":
                raise InvalidImprintError("Unsupported imprint")
            i = TextImprint(i["text"], i["colors"], i["background"])
        if not isinstance(s["data"], str) or not s["data"].strip():
            raise InvalidOptionError("Invalid destination")
        verify(raw, s["data"], allow_unverified is True)
        qr = generate(
            s["data"],
            i,
            encoding=s["encoding"],
            min_version=s["minVersion"],
            max_version=s["maxVersion"],
            min_error_correction=s["minErrorCorrection"], scale=s["scale"], border=s["border"],
        )
        return qr
    except (KeyError, TypeError, json.JSONDecodeError, RecursionError) as exc:
        raise InvalidOptionError("Invalid ImprintQR settings") from exc


@dataclass(frozen=True)
class _BDFGlyph:
    width: int
    height: int
    x_offset: int
    y_offset: int
    advance: int
    rows: tuple[tuple[bool, ...], ...]


@dataclass(frozen=True)
class _TextOverlay:
    foreground: Image.Image
    white_area: Image.Image
    colors: Image.Image


@lru_cache(maxsize=1)
def _bitmap_resource():
    resource = json.loads(Path(__file__).with_name("Tiny5.bitmap.json").read_bytes())
    if type(resource.get("formatVersion")) is not int or resource["formatVersion"] != 1:
        raise ValueError("Unsupported internal bitmap format")
    return resource


def _font_version():
    return _bitmap_resource()["version"]


# Tiny5 Project Authors, SIL OFL 1.1. See assets/fonts/Tiny5/SOURCE.md.
@lru_cache(maxsize=1)
def _load_tiny5_bdf() -> dict[str, _BDFGlyph]:
    """Expand the packed BDF rows with the original advance and offsets."""
    packed = _bitmap_resource()
    glyphs = {}
    for code, advance, width, x, y, *bits in packed["glyphs"]:
        rows = tuple(
            tuple(bool(value & (1 << (width - 1 - column))) for column in range(width))
            for value in bits
        )
        glyphs[chr(code)] = _BDFGlyph(width, len(rows), x, y, advance, rows)
    return glyphs


def _text_bitmap(text: str) -> Image.Image:
    """Lay out the exact Tiny5 BDF pixels and their native advance widths."""
    font = _load_tiny5_bdf()
    positioned: list[tuple[_BDFGlyph, int]] = []
    pen_x = 0
    unsupported = []
    for character in text:
        glyph = font.get(character)
        if glyph is None:
            unsupported.append(f"U+{ord(character):04X}")
            continue
        if glyph.width and glyph.height:
            positioned.append((glyph, pen_x))
        pen_x += glyph.advance

    if unsupported:
        raise UnsupportedGlyphError("Tiny5 BDF does not contain: " + ", ".join(unsupported))
    if not positioned:
        raise ValueError("text must contain at least one visible character")

    min_x = min(pen + glyph.x_offset for glyph, pen in positioned)
    max_x = max(pen + glyph.x_offset + glyph.width for glyph, pen in positioned)
    min_y = min(glyph.y_offset for glyph, _ in positioned)
    max_y = max(glyph.y_offset + glyph.height for glyph, _ in positioned)
    image = Image.new("L", (max_x - min_x, max_y - min_y), 0)
    pixels = image.load()
    for glyph, pen in positioned:
        x0 = pen + glyph.x_offset - min_x
        # BDF y coordinates grow upward; Pillow rows grow downward.
        y0 = max_y - (glyph.y_offset + glyph.height)
        for row_index, row in enumerate(glyph.rows):
            for column_index, is_set in enumerate(row):
                if is_set:
                    pixels[x0 + column_index, y0 + row_index] = 255
    return image


def _normalize_lines(text: str | list[str]) -> tuple[str, ...]:
    if isinstance(text, str):
        if "\n" in text or "\r" in text:
            raise ValueError("for multiple lines, pass text as a list of strings")
        lines = (text,)
    elif isinstance(text, list):
        lines = tuple(text)
        if not all(isinstance(line, str) for line in lines):
            raise ValueError("every text line must be a string")
        if any("\n" in line or "\r" in line for line in lines):
            raise ValueError("sequence items must each contain exactly one line")
    else:
        raise ValueError("text must be one string or a list of strings")
    if not lines:
        raise ValueError("text must contain at least one line")
    if any(not line.strip() for line in lines):
        raise ValueError("text lines cannot be empty")
    return lines


def _parse_color(value) -> tuple[int, int, int]:
    if isinstance(value, str) and not re.fullmatch(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", value):
        raise ValueError("Use #RGB or #RRGGBB")
    try:
        if not isinstance(value, (list, tuple, str)):
            raise ValueError
        color = ImageColor.getrgb(value) if isinstance(value, str) else tuple(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "each font color must be a Pillow color such as '#0054A4' or an RGB tuple"
        ) from exc
    if len(color) != 3 or any(
        type(component) != int or not 0 <= component <= 255 for component in color
    ):
        raise ValueError("each font color must be an RGB color")
    return color


def _normalize_colors(colors, line_count: int) -> tuple[tuple[int, int, int], ...]:
    if isinstance(colors, str) or (
        isinstance(colors, (list, tuple))
        and len(colors) == 3
        and all(isinstance(component, int) for component in colors)
    ):
        color = _parse_color(colors)
        return (color,) * line_count
    if not isinstance(colors, (list, tuple)):
        raise ValueError("colors must be one color or one color per text line")
    if len(colors) != line_count:
        raise ValueError("when supplying multiple colors, provide exactly one per text line")
    return tuple(_parse_color(color) for color in colors)


def _make_text_overlay(
    line_pixels: Sequence[Image.Image],
    colors: Sequence[tuple[int, int, int]],
    background: str,
) -> _TextOverlay:
    text_width = max(line.width for line in line_pixels)
    text_height = sum(line.height for line in line_pixels) + len(line_pixels) - 1
    overlay_size = (text_width + 2, text_height + 2)
    foreground = Image.new("L", overlay_size, 0)
    color_pixels = Image.new("RGB", overlay_size, "white")
    line_bounds = []

    line_y = 1
    for pixels_image, color in zip(line_pixels, colors):
        line_x = 1 + (text_width - pixels_image.width) // 2
        line_bounds.append((line_x, line_y, pixels_image.width, pixels_image.height, pixels_image))
        foreground.paste(pixels_image, (line_x, line_y))
        source = pixels_image.load()
        destination = color_pixels.load()
        for y in range(pixels_image.height):
            for x in range(pixels_image.width):
                if source[x, y]:
                    destination[line_x + x, line_y + y] = color
        line_y += pixels_image.height + 1

    if background == "box":
        white_area = Image.new("L", overlay_size, 255)
    elif background == "boxes":
        white_area = Image.new("L", overlay_size, 0)
        for line_x, line_y, line_width, line_height, _ in line_bounds:
            line_box = Image.new("L", (line_width + 2, line_height + 2), 255)
            white_area.paste(line_box, (line_x - 1, line_y - 1))
    else:
        # Fill horizontally between each row's outermost letter pixels. This
        # clears internal gaps and concavities while allowing QR modules beyond
        # the line's true left/right margins. Then add an eight-neighbor,
        # one-module border around that filled silhouette.
        silhouette = Image.new("L", overlay_size, 0)
        silhouette_pixels = silhouette.load()
        for line_x, line_y, _, line_height, pixels_image in line_bounds:
            source = pixels_image.load()
            for y in range(line_height):
                occupied = [x for x in range(pixels_image.width) if source[x, y]]
                if occupied:
                    for x in range(min(occupied), max(occupied) + 1):
                        silhouette_pixels[line_x + x, line_y + y] = 255
        white_area = silhouette.filter(ImageFilter.MaxFilter(3))
    return _TextOverlay(foreground, white_area, color_pixels)


def _candidate_matrix(raw, overlay: _TextOverlay):
    matrix = [
        [(0, 0, 0) if value else (255, 255, 255) for value in row]
        for row in getattr(raw, "matrix", raw)
    ]
    size = len(matrix)
    if overlay is None:
        return matrix
    overlay_width, overlay_height = overlay.foreground.size
    if overlay_width > size or overlay_height > size:
        return None

    x0, y0 = (size - overlay_width) // 2, (size - overlay_height) // 2
    foreground = overlay.foreground.load()
    white_area = overlay.white_area.load()
    colors = overlay.colors.load()
    for y in range(overlay_height):
        for x in range(overlay_width):
            if white_area[x, y]:
                matrix[y0 + y][x0 + x] = (255, 255, 255)
            if foreground[x, y]:
                matrix[y0 + y][x0 + x] = colors[x, y]
    return matrix


def _render(matrix: Sequence[Sequence[tuple[int, int, int]]], scale=16, border=4):
    # Scale the quiet zone together with the modules. Only one full-size image is live.
    n = len(matrix)
    side = n + 2 * border
    modules = Image.new("RGB", (n, n))
    modules.putdata([rgb for row in matrix for rgb in row])
    if border:
        canvas = Image.new("RGB", (side, side), "white")
        canvas.paste(modules, (border, border))
        modules = canvas
    if scale == 1:
        return modules
    return modules.resize((side * scale, side * scale), Image.Resampling.NEAREST)


def _decodes_exactly(image: Image.Image, expected: str) -> bool:
    result = zxingcpp.read_barcode(
        image, formats=zxingcpp.BarcodeFormat.QRCode, text_mode=zxingcpp.TextMode.Plain
    )
    return result is not None and result.text == expected


def _degraded_sample(
    image: Image.Image,
    module_count: int,
    pixels_per_module: int,
    blur_radius: float,
    rotation_degrees: float,
) -> Image.Image:
    """Approximate a mildly blurred, lower-resolution camera sample."""
    total_modules = module_count + 8  # four-module quiet zone on every side
    side = total_modules * pixels_per_module
    sample = image.resize((side, side), Image.Resampling.LANCZOS)
    if rotation_degrees:
        sample = sample.rotate(
            rotation_degrees,
            resample=Image.Resampling.BILINEAR,
            expand=False,
            fillcolor="white",
        )
    if blur_radius:
        sample = sample.filter(ImageFilter.GaussianBlur(blur_radius))
    return sample


def _rank(candidates, data):
    """Visit better tie-breaks first so equal upper bounds can be pruned."""
    ordered = sorted(candidates, key=lambda item: (_mask_penalty(item[2]), item[0]))
    best = -1
    for mask, image, matrix in ordered:
        score = 0
        for weight in range(len(_RESILIENCE_PROFILES), 0, -1):
            if score + weight * (weight + 1) // 2 <= best:
                break
            sample = _degraded_sample(image, len(matrix), *_RESILIENCE_PROFILES[weight - 1])
            if _decodes_exactly(sample, data):
                score += weight
        if score > best:
            best, winner = score, (mask, image)
        if best == 21:
            break
    return winner[0], best


def _is_dark(value: tuple[int, int, int]) -> bool:
    red, green, blue = value
    return 299 * red + 587 * green + 114 * blue < 128_000


def _mask_penalty(matrix: Sequence[Sequence[tuple[int, int, int]]]) -> int:
    """Calculate the QR mask-pattern penalty after applying the text overlay.

    This follows the four QR mask-evaluation rules and is used only to break
    ties between candidates with the same degraded-image score.
    """
    dark = [[_is_dark(value) for value in row] for row in matrix]
    size = len(dark)
    penalty = 0

    # Rule 1: runs of five or more equal modules in rows and columns.
    for sequence in list(dark) + [list(column) for column in zip(*dark)]:
        run_value = sequence[0]
        run_length = 1
        for value in sequence[1:]:
            if value == run_value:
                run_length += 1
            else:
                if run_length >= 5:
                    penalty += 3 + run_length - 5
                run_value = value
                run_length = 1
        if run_length >= 5:
            penalty += 3 + run_length - 5

    # Rule 2: monochrome 2-by-2 blocks.
    for y in range(size - 1):
        for x in range(size - 1):
            value = dark[y][x]
            if dark[y][x + 1] == value and dark[y + 1][x] == value and dark[y + 1][x + 1] == value:
                penalty += 3

    # Rule 3: finder-like 1:1:3:1:1 patterns with four light modules before
    # or after. The two 11-module patterns cover both orientations.
    finder_patterns = (
        (True, False, True, True, True, False, True, False, False, False, False),
        (False, False, False, False, True, False, True, True, True, False, True),
    )
    for sequence in list(dark) + [list(column) for column in zip(*dark)]:
        for start in range(size - 10):
            if tuple(sequence[start : start + 11]) in finder_patterns:
                penalty += 40

    # Rule 4: distance from a 50/50 dark-light balance, in 5% steps.
    dark_count = sum(sum(row) for row in dark)
    penalty += int(abs(100 * dark_count / (size * size) - 50) // 5) * 10
    return penalty


def _encode(data, version, error, mask, encoding):
    if encoding == "auto":
        return segno.make_qr(
            data, version=version, error=error, mask=mask, boost_error=False
        ).matrix
    qr = _byte_symbol(data, version, error)
    qr.makeImpl(False, mask)
    return qr.modules


def _byte_symbol(data, version, error):
    """Build one shared data/parity stream for every mask of this symbol."""
    level = getattr(qrcode.constants, "ERROR_CORRECT_" + error)
    qr = qrcode.QRCode(version=version, border=0, error_correction=level)
    payload = data.encode("utf-8")
    if data.isascii():
        qr.add_data(QRData(payload, mode=MODE_8BIT_BYTE))
        return qr

    # qrcode has no ECI segment API. Prefix UTF-8 assignment 26 before byte mode.
    blocks = qrcode.base.rs_blocks(version, level)
    capacity = sum(block.data_count for block in blocks) * 8
    width = qrcode.util.length_in_bits(MODE_8BIT_BYTE, version)
    required = 12 + 4 + width + 8 * len(payload)
    if required > capacity:
        raise DataOverflowError("UTF-8 data exceeds symbol capacity")
    bits = qrcode.util.BitBuffer()
    bits.put(7, 4)
    bits.put(26, 8)
    bits.put(MODE_8BIT_BYTE, 4)
    bits.put(len(payload), width)
    for byte in payload:
        bits.put(byte, 8)
    # The ECI and byte headers together occupy whole bytes. A spare byte
    # contains the terminator and zero alignment bits, then alternating pads.
    remaining = (capacity - required) // 8
    if remaining:
        bits.put(0, 8)
        for i in range(remaining - 1):
            bits.put(0x11 if i % 2 else 0xEC, 8)
    qr.data_cache = qrcode.util.create_bytes(bits, blocks)
    return qr


def _masks(data, version, error, encoding):
    """Share encoded data and parity within one byte-mode level only."""
    if encoding == "auto":
        for mask in range(8):
            yield _encode(data, version, error, mask, encoding)
        return
    qr = _byte_symbol(data, version, error)
    for mask in range(8):
        # The encoder's own mask search reuses data_cache via this method.
        qr.makeImpl(False, mask)
        yield qr.modules


def _verified(matrix, data, scale, border, lettered, reference, mask):
    sizes = [(scale, border)]
    if lettered:
        sizes.extend((s, 4) for s in (4, 16, 3, 5, 6, 8, 10, 12))
    for size in dict.fromkeys(sizes):
        ok = _decodes_exactly(_render(matrix, *size), data)
        if size == (16, 4):
            reference[mask] = ok
        if not ok:
            return False
    return True


def generate(
    data: str,
    imprint=None,
    *,
    colors=None,
    background=None,
    encoding="byte",
    min_version=1,
    max_version=40,
    min_error_correction="L",
    scale=16,
    border=4,
) -> QRResult:
    """Generate a validated ordinary QR or a text imprint within the specified constraints."""
    if (
        type(min_version) != int
        or type(max_version) != int
        or not 1 <= min_version <= max_version <= 40
        or min_error_correction not in _EC_LEVELS
    ):
        raise ConstraintError("Require 1 <= min_version <= max_version <= 40 and H, Q, M or L")
    if encoding not in ("auto", "byte"):
        raise InvalidOptionError("Invalid encoding")
    if not isinstance(data, str) or not data.strip():
        raise InvalidOptionError("Supply nonblank string data")
    try:
        byte_length = len(data.encode("utf8"))
    except UnicodeEncodeError as exc:
        raise InvalidOptionError("Data contains an unpaired Unicode surrogate") from exc
    if byte_length > (2953 if encoding == "byte" else 7089):
        raise CapacityError("Data exceeds QR capacity")
    if imprint is None or isinstance(imprint, TextImprint):
        if colors is not None or background is not None:
            raise InvalidOptionError("Flat styling requires a string or list imprint")
    else:
        imprint = TextImprint(
            imprint,
            "#000000" if colors is None else colors,
            "block" if background is None else background,
        )
    overlay = None
    if imprint:
        overlay = _make_text_overlay(
            tuple(_text_bitmap(t) for t in imprint.text),
            imprint.colors,
            {"block": "box", "lines": "boxes", "outline": "outline"}[imprint.background],
        )
        min_fit = (max(overlay.foreground.size) - 17 + 3) // 4
        if min_fit > max_version:
            raise CapacityError("Imprint exceeds maximum version")
    else:
        min_fit = 1
    attempts = 0

    def finish(matrix, mask, margin, words, version, error):
        return QRResult(
            tuple(map(tuple, matrix)), data, imprint, version, error, mask, attempts,
            encoding, min_version, max_version, min_error_correction,
            Diagnostics(1, None, margin if imprint else None, words), scale, border,
        )

    # Anchor recovery at the first level that passes the original clean check.
    # A weak imprint must not silently trade correction for a smaller grid.
    floor = _EC_LEVELS.index(min_error_correction)
    anchor = None
    for version in range(max(min_version, min_fit), max_version + 1):
        if anchor is not None and version > anchor + 3:
            break
        for error in _EC_LEVELS[:floor + 1]:
            candidates = []
            reference = {}
            grids = _masks(data, version, error, encoding)
            for mask in range(8):
                try:
                    raw = next(grids)
                except (segno.DataOverflowError, DataOverflowError):
                    break
                matrix = _candidate_matrix(raw, overlay)
                if matrix is None:
                    continue
                _size(scale, border, len(matrix))
                attempts += 1
                margin, words = damage(raw, matrix, version, error) if imprint else (1, 0)
                candidates.append((-margin, words, mask, matrix))
            for neg, words, mask, matrix in sorted(candidates):
                if neg < 0 and _verified(matrix, data, scale, border, bool(imprint), reference, mask):
                    return finish(matrix, mask, -neg, words, version, error)
            if anchor is None and any(
                reference[m] if m in reference else _decodes_exactly(_render(grid), data)
                for _, _, m, grid in candidates
            ):
                anchor, floor = version, _EC_LEVELS.index(error)
                break
    if not attempts:
        raise CapacityError("Data exceeds permitted capacity")
    raise GenerationError("No verified candidate within the size and correction limits")
