"""Generate QR symbols with independently readable lettering."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Sequence


import qrcode
from qrcode.util import QRData, MODE_8BIT_BYTE
from qrcode.exceptions import DataOverflowError
import segno
import zxingcpp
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


@dataclass(frozen=True)
class QRResult:
    """A validated QR result plus useful generation metadata."""

    image: Image.Image
    url: str
    text: str
    font_color: tuple[int, int, int]
    lines: tuple[str, ...]
    line_colors: tuple[tuple[int, int, int], ...]
    text_background: str
    version: int
    error_correction: str
    mask: int
    module_count: int
    box_size: int
    border: int

    def save(self, path: str | Path, **kwargs) -> None:
        """Save as PNG (or any format inferred by Pillow from ``path``)."""
        self.image.save(path, **kwargs)

    def display(self):
        """Display inline in Colab/Jupyter and return the display handle."""
        from IPython.display import display

        return display(self.image)

    def render(self, box_size: int = 16, border: int = 4) -> Image.Image:
        """Return a crisp nearest-neighbor rendering at another module size."""
        if box_size < 1 or border < 4:
            raise ValueError("box_size must be >= 1 and border must be >= 4")
        inner = self.image.crop(
            (
                self.border * self.box_size,
                self.border * self.box_size,
                self.image.width - self.border * self.box_size,
                self.image.height - self.border * self.box_size,
            )
        ).resize((self.module_count, self.module_count), Image.Resampling.NEAREST)
        canvas = Image.new(
            "RGB",
            ((self.module_count + 2 * border) * box_size,) * 2,
            "white",
        )
        canvas.paste(
            inner.resize(
                (self.module_count * box_size,) * 2, Image.Resampling.NEAREST
            ),
            (border * box_size, border * box_size),
        )
        return canvas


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
def _load_tiny5_bdf() -> dict[str, _BDFGlyph]:
    """Parse Tiny5's canonical BDF bitmap and Unicode character map."""
    lines = Path(__file__).with_name("Tiny5.bdf").read_text(encoding="ascii").splitlines()
    glyphs: dict[str, _BDFGlyph] = {}
    encoding = -1
    advance = 0
    box = (0, 0, 0, 0)
    bitmap_rows: list[str] = []
    reading_bitmap = False

    for line in lines:
        if line.startswith("STARTCHAR "):
            encoding = -1
            advance = 0
            box = (0, 0, 0, 0)
            bitmap_rows = []
            reading_bitmap = False
        elif line.startswith("ENCODING "):
            encoding = int(line.split()[1])
        elif line.startswith("DWIDTH "):
            advance = int(line.split()[1])
        elif line.startswith("BBX "):
            values = line.split()[1:5]
            box = tuple(map(int, values))
        elif line == "BITMAP":
            reading_bitmap = True
        elif line == "ENDCHAR":
            width, height, x_offset, y_offset = box
            rows = []
            for hexadecimal in bitmap_rows:
                bit_count = len(hexadecimal) * 4
                value = int(hexadecimal, 16)
                rows.append(
                    tuple(bool(value & (1 << (bit_count - 1 - x))) for x in range(width))
                )
            if encoding >= 0:
                glyphs[chr(encoding)] = _BDFGlyph(
                    width, height, x_offset, y_offset, advance, tuple(rows)
                )
            reading_bitmap = False
        elif reading_bitmap:
            bitmap_rows.append(line)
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
        raise ValueError("Tiny5 BDF does not contain: " + ", ".join(unsupported))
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
    try:
        color = ImageColor.getrgb(value) if isinstance(value, str) else tuple(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "each font color must be a Pillow color such as '#0054A4' or an RGB tuple"
        ) from exc
    if len(color) != 3 or any(
        not isinstance(component, int) or not 0 <= component <= 255
        for component in color
    ):
        raise ValueError("each font color must be an RGB color")
    return color


def _normalize_colors(font_color, line_count: int) -> tuple[tuple[int, int, int], ...]:
    if isinstance(font_color, str) or (
        isinstance(font_color, tuple)
        and len(font_color) == 3
        and all(isinstance(component, int) for component in font_color)
    ):
        color = _parse_color(font_color)
        return (color,) * line_count
    if not isinstance(font_color, list):
        raise ValueError("font_color must be one color or one color per text line")
    if len(font_color) != line_count:
        raise ValueError("when supplying multiple colors, provide exactly one per text line")
    return tuple(_parse_color(color) for color in font_color)


def _make_text_overlay(
    line_pixels: Sequence[Image.Image],
    colors: Sequence[tuple[int, int, int]],
    text_background: str,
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
        line_bounds.append(
            (line_x, line_y, pixels_image.width, pixels_image.height, pixels_image)
        )
        foreground.paste(pixels_image, (line_x, line_y))
        source = pixels_image.load()
        destination = color_pixels.load()
        for y in range(pixels_image.height):
            for x in range(pixels_image.width):
                if source[x, y]:
                    destination[line_x + x, line_y + y] = color
        line_y += pixels_image.height + 1

    if text_background == "box":
        white_area = Image.new("L", overlay_size, 255)
    elif text_background == "boxes":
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
    matrix = [[(0, 0, 0) if value else (255, 255, 255) for value in row]
              for row in getattr(raw, "matrix", raw)]
    size = len(matrix)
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


def _render(matrix: Sequence[Sequence[tuple[int, int, int]]], box_size=16, border=4):
    size = len(matrix)
    modules = Image.new("RGB", (size, size), "white")
    pixels = modules.load()
    for y, row in enumerate(matrix):
        for x, value in enumerate(row):
            pixels[x, y] = value
    canvas = Image.new("RGB", ((size + 2 * border) * box_size,) * 2, "white")
    canvas.paste(
        modules.resize((size * box_size,) * 2, Image.Resampling.NEAREST),
        (border * box_size, border * box_size),
    )
    return canvas


def _decodes_exactly(image: Image.Image, expected: str) -> bool:
    result = zxingcpp.read_barcode(image)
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


def _resilience_score(image: Image.Image, expected: str, module_count: int) -> int:
    """Return a weighted score for exact decoding after mild degradation."""
    score = 0
    for severity, profile in enumerate(_RESILIENCE_PROFILES, start=1):
        sample = _degraded_sample(image, module_count, *profile)
        if _decodes_exactly(sample, expected):
            # Harder profiles receive more weight while easier passes still
            # distinguish candidates that fail before reaching them.
            score += severity
    return score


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
            if (
                dark[y][x + 1] == value
                and dark[y + 1][x] == value
                and dark[y + 1][x + 1] == value
            ):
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


def _encode(url, version, error, mask, encoding):
    if encoding == "auto":
        return segno.make_qr(url, version=version, error=error, mask=mask,
                             boost_error=False).matrix
    qr = qrcode.QRCode(version=version, border=0, mask_pattern=mask,
                       error_correction=getattr(qrcode.constants, "ERROR_CORRECT_" + error))
    qr.add_data(QRData(url.encode("utf-8"), mode=MODE_8BIT_BYTE))
    qr.make(fit=False)
    return qr.get_matrix()


def generate(
    url: str,
    font_color: str | tuple[int, int, int] | list[str | Sequence[int]],
    text: str | list[str],
    text_background: str = "box",
    *, encoding: str = "auto",
) -> QRResult:
    """Create the smallest, highest-viable-EC lettered QR that truly decodes.

    ``text`` is either one string or a nonempty list of line strings. There is
    no artificial line-count limit. ``font_color`` may be one color for every
    line or a list containing exactly one color per line. ``text_background``
    is ``"box"`` (default), ``"boxes"`` for one rectangle per line, or
    ``"outline"`` for a filled exterior silhouette with a one-module border.

    Set encoding="byte" for one UTF-8 segment shared with JavaScript.
    Search order is QR version 1..40. Within each version it is H, Q, M, L.
    At the first error-correction level with a successful candidate, all eight
    masks are evaluated. The mask with the highest degraded-image decode score
    is returned; the standard QR mask penalty and then mask number break ties.
    """
    if encoding not in ("auto", "byte"):
        raise ValueError("encoding must be auto or byte")
    if not isinstance(url, str) or not url.strip():
        raise ValueError("url must be a non-empty string")
    if text_background not in {"box", "boxes", "outline"}:
        raise ValueError("text_background must be 'box', 'boxes', or 'outline'")
    lines = _normalize_lines(text)
    colors = _normalize_colors(font_color, len(lines))

    line_pixels = tuple(_text_bitmap(line) for line in lines)
    overlay = _make_text_overlay(line_pixels, colors, text_background)
    if overlay.foreground.width > 177 or overlay.foreground.height > 177:
        raise ValueError(
            "the text block is physically larger than QR Version 40's "
            "177-by-177-module matrix"
        )
    minimum_version = max(1, (max(overlay.foreground.size) - 17 + 3) // 4)
    for version in range(minimum_version, 41):
        for error in _EC_LEVELS:
            successful = []
            for mask in range(8):
                try:
                    raw = _encode(url, version, error, mask, encoding)
                except (segno.DataOverflowError, DataOverflowError):
                    break
                matrix = _candidate_matrix(raw, overlay)
                if matrix is None:
                    continue
                image = _render(matrix)
                if _decodes_exactly(image, url):
                    successful.append(
                        (
                            _resilience_score(image, url, len(matrix)),
                            _mask_penalty(matrix),
                            mask,
                            image,
                        )
                    )
            if successful:
                _, _, mask, image = min(
                    successful,
                    key=lambda candidate: (
                        -candidate[0],  # highest degraded-image score
                        candidate[1],   # lowest QR mask penalty
                        candidate[2],   # deterministic final tie-break
                    ),
                )
                return QRResult(
                    image=image,
                    url=url,
                    text="\n".join(lines),
                    font_color=colors[0],
                    lines=lines,
                    line_colors=colors,
                    text_background=text_background,
                    version=version,
                    error_correction=error,
                    mask=mask,
                    module_count=len(matrix),
                    box_size=16,
                    border=4,
                )
    raise RuntimeError(
        "No QR version through 40 decoded successfully. Try fewer or shorter lines, "
        "a darker font color, or text_background='outline'."
    )


__all__ = ["QRResult", "generate"]
