"""Historical camera simulations and penalties for reproducing early studies."""
from typing import Sequence
from PIL import Image, ImageFilter
from imprintqr.core import _decodes_exactly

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
