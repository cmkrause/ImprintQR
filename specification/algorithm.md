# ImprintQR algorithm • draft 0.1

## Inputs and layout

Accept a nonblank payload, one or more nonblank lines of supported Tiny5 characters, and one RGB color per line. Use #RRGGBB for portable colors. The payload is preserved verbatim. Each line is a separate string. Reject unsupported glyphs and invalid backgrounds.

Rasterize each line from Tiny5 BDF advances and glyph offsets. One bitmap pixel occupies one module. Center lines in the widest line, with one empty row between lines and one module of padding around the block. Round all centering offsets down.

| Background | Modules cleared to white before drawing text |
| --- | --- |
| box | Entire padded block |
| boxes | Union of each line's bounding rectangle padded by one module |
| outline | For each occupied row of each line, fill from first to last ink pixel inclusive. Expand that union one module in all eight directions. |

Paint only the original ink pixels in the specified colors. Preserve modules outside the clearing mask.

## Selection

1. For versions v from 1 through 40, skip any side 17 + 4v smaller than the padded block in either dimension. Reject blocks exceeding 177 modules.
2. At each version try H, Q, M, L in order. Skip levels lacking capacity for the payload.
3. For each mask from 0 to 7, encode at that exact version and level. Center the block on the symbol, apply the overlay, then add a four-module white quiet zone.
4. Require exact recovery of the payload from the composited rendering. Continue on failure. At the first version and level with a passing mask, apply the selected profile below. Never return an unverified fallback.
5. Return pixels or image plus version, correction level, mask and unpadded module count. Report failure if no candidate succeeds.

## Validation profiles

**Fast (JavaScript).** Encode with qrcode. Test at four pixels per module with jsQR, without inversion. Choose the first passing mask. Canvas export defaults to 12 pixels per module.

**Resilience (Python).** Encode with Segno. Require a clean ZXing-C++ decode at 16 pixels per module. For every passing mask independently resample the clean image with Lanczos, rotate with bilinear interpolation on white without expanding, then apply Gaussian blur. Sum weights for exact decodes.

| Pixels/module | Rotation (degrees) | Blur radius (pixels) | Weight |
|---:|---:|---:|---:|
|5|0.25|0.30|1|
|4|-0.40|0.45|2|
|3|0.65|0.60|3|
|2|-0.35|0.20|4|
|2|0.70|0.50|5|
|2|-0.80|0.70|6|

Maximize score (0–21), then minimize the post-overlay pattern penalty, then mask index. The penalty uses dark runs, light runs, uniform squares, finder-like patterns and dark fraction as implemented in [core.py](../python/src/imprintqr/core.py).

## Limits

At most 1,280 clean candidates and 48 extra degraded samples are tested per search. No protected-region exclusion is applied inside the centered block. Passing a software decoder does not guarantee readability after printing, compression, glare or camera motion. A successful decode also says nothing about legibility of low-contrast lettering.

## Encoding policy

The default auto policy preserves each library's original encoder. Use Python
`generate(url, color, text, encoding="byte")` or JavaScript
`generate(url, lines, mode, undefined, "byte")` to request a single UTF-8 byte
segment without an ECI header. The fourth JS argument remains the progress callback.
This policy aligns the underlying grid at fixed version, correction level and mask.
Selection profiles may still choose different masks. Readers may interpret non-ASCII
bytes differently. Retain auto when numeric compression or legacy reproduction matters.
