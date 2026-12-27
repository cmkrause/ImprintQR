# ImprintQR algorithm • selection specification 0.4

## Inputs and layout

Accept a nonblank payload, optionally one or more nonblank lines of supported Tiny5 characters, and one RGB color per line. Use #RRGGBB for portable colors. The payload is preserved verbatim. Each line is a separate string. Reject unsupported glyphs and invalid backgrounds.

Rasterize each line from Tiny5 BDF advances and glyph offsets. One bitmap pixel occupies one module. Center lines in the widest line, with one empty row between lines and one module of padding around the block. Round all centering offsets down.

| Background | Modules cleared to white before drawing text |
| --- | --- |
| block | Entire padded block |
| lines | Union of each line's bounding rectangle padded by one module |
| outline | For each occupied row of each line, fill from first to last ink pixel inclusive. Expand that union one module in all eight directions. |

Paint only the original ink pixels in the specified colors. Preserve modules outside the clearing mask.

## Selection

1. For versions v within the requested inclusive bounds (default 1 through 40), skip any side 17 + 4v smaller than the padded block in either dimension. Reject blocks exceeding 177 modules.
2. At each version try H, Q, M, L in order. Skip levels below the requested minimum and levels lacking capacity for the payload.
3. For each mask from 0 to 7, encode at that exact version and level. Center the block on the symbol, apply the overlay, then add a four-module white quiet zone.
4. Require exact recovery of the payload from the composited rendering. Continue on failure. At the first version and level with a passing mask, apply the selected profile below. Never return an unverified fallback.
5. Return pixels or image plus version, correction level, mask and unpadded module count. Report failure if no candidate succeeds.

## Validation profiles

Both engines support both profiles. Both libraries default to resilient. Studio starts in fast mode. The clean check uses jsQR without inversion at four pixels per module in JavaScript and ZXing-C++ at 16 in Python.

**Fast.** Return the first passing mask in ascending order.

**Resilient.** Collect all clean passes at the first viable version and correction level. Return a sole survivor immediately. Otherwise, the score is the sum of the following weights for exact payload recovery. Generate each sample independently with a four-module white margin.

Python resizes the 16-pixel raster with Lanczos, rotates with bilinear interpolation on white, then applies Pillow Gaussian blur. JavaScript rasterizes directly at the target size, rotates bilinearly about the center on white, then applies separable normalized Gaussian weights exp(-d²/(2 sigma²)) with radius ceil(3 sigma) and white boundaries. Its intermediate channels are clamped to bytes. These rendering and decoder differences can change the winning mask.

| Pixels/module | Rotation (degrees) | Blur radius (pixels) | Weight |
|---:|---:|---:|---:|
|5|0.25|0.30|1|
|4|-0.40|0.45|2|
|3|0.65|0.60|3|
|2|-0.35|0.20|4|
|2|0.70|0.50|5|
|2|-0.80|0.70|6|

Maximize score (0–21), then minimize post-overlay penalty, then mask number. Exclude the quiet zone. A module is dark if 299R + 587G + 114B < 128000. Add the following penalties.

- Each row or column run of length k ≥ 5 contributes k − 2.
- Each uniform 2×2 contributes 3.
- Each overlapping row or column match of 10111010000 or 00001011101 contributes 40 (dark = 1).
- Add 10 times floor(abs(percent dark − 50) / 5).

Evaluate in ascending (penalty, mask) order and test weights from 6 down to 1. With weight w next, the maximum reachable score is current score + w(w+1)/2. Stop that candidate if this bound is at most the incumbent score, because the incumbent wins ties. A score of 21 ends the search.

Run `node experiments/ranking.mjs` after building to compare optimized and exhaustive JavaScript selection on six cases. The Python profile test also checks exhaustive selection. These checks establish search equivalence on the fixtures only.

## Limits

At most 1,280 clean candidates and 48 extra degraded samples are tested per search. No protected-region exclusion is applied inside the centered block. Passing a software decoder does not guarantee readability after printing, compression, glare or camera motion. A successful decode also says nothing about legibility of low-contrast lettering.

## Encoding policy

Both libraries default to a single UTF-8 byte segment without an ECI header. This aligns the source grid at fixed version, correction level and mask. Readers may interpret non-ASCII bytes differently. Choose `encoding` of `auto` for encoder-specific segmentation (Segno in Python and qrcode in JavaScript), which can improve numeric capacity.

## Public defaults

Use `data` for the encoded string and `imprint` for the optional visible design. Broadcast a single color across all lines. The defaults are black (#000000), a single white box, 16 pixels per module and a four-module border. See the [API examples](../README.md#shared-options).

For ordinary symbols skip overlay composition. Count attempts at clean validation. Store editable settings per the [design format](design.md). Selection may differ because each engine validates and ranks with its own decoder.
