# ImprintQR algorithm • selection specification 0.8

Selection 0.8 keeps the 0.7 search in steps 1–7 and adds the constrained fallback in step 8. The selection revision is independent of the package version and [editable design format](design.md). See the [development checks](../experiments/external/selection08.md) and [independent validation](../experiments/holdout/).

## Inputs and layout

Accept a nonblank payload, optionally one or more nonblank lines of supported Tiny5 characters, and one RGB color per line. Use #RRGGBB for portable colors. The payload is preserved verbatim. Each line is a separate string. Reject unsupported glyphs and invalid backgrounds.

Rasterize each line from Tiny5 BDF advances and glyph offsets. One bitmap pixel occupies one module. Center lines in the widest line, with one empty row between lines and one module of padding around the block. Round all centering offsets down.

| Background | Modules cleared to white before drawing text |
| --- | --- |
| block | Entire padded block |
| lines | Union of each line's bounding rectangle padded by one module |
| outline | For each occupied row of each line, fill from first to last ink pixel inclusive. Expand that union one module in all eight directions. |

Paint only the original ink pixels in the specified colors. Preserve modules outside the clearing mask.

## Selection and verification

1. Respect the inclusive version limits (1–40 by default). Skip grids smaller than the padded imprint. Try H, Q, M, L down to the requested minimum, skipping levels without payload capacity.
2. Encode masks 0–7 at the current level. Center the overlay without altering its text, color, spacing or background. A module is dark if 299R + 587G + 114B < 128000.
3. Traverse the source grid in transmission order, alternating upward and downward two-column stripes from the bottom right. Skip the vertical timing column, all reserved cells and trailing remainder bits. Each eight transmitted bits form one codeword. Charge a changed codeword once to its original Reed–Solomon block. Interleave data bytes in rounds with short blocks skipping the last partial round. Restart at block zero for parity.
4. For each block subtract the count of changed words from half its parity length rounded down. Reject imprinted candidates if any block has less than one word left. Repeat the eligibility check at luminance cutoffs 96 and 160, a conservative ±32 range around 128 for midtone ink. Skip a cutoff if no ink changes classification. Each cutoff must leave at least one word in every block. Keep the nominal 128 metrics for ranking and diagnostics. The alternative thresholds are a heuristic, not a model of any specific camera. This models thresholded damage and cannot detect changes to reserved patterns.
5. Try eligible masks in descending order of minimum remaining margin, then ascending total changed words, then ascending mask. Ordinary codes have no structural preference.
6. Require exact text at the requested scale and border. For imprints also check 3, 4, 5, 6, 8, 10, 12 and 16 pixels per module with a four-module quiet zone. Python restricts ZXing-C++ to QR Code Model 2 for generation and export. Editable image import checks the broader QR family for multiple symbols. JavaScript uses jsQR without inversion. Stop on the first verified match.
7. If a level has no eligible verified result but does have a clean read at the original reference scale (16 in Python, 4 in JS), use it as the recovery baseline. Advance to larger versions without lowering correction below that baseline. Stop after three additional versions or at the caller's maximum, whichever comes first. Continue normal capacity search until the baseline is found. If the ordinary search fails, check the fallback conditions below before rejecting the request.
8. Only for an imprint with ASCII payload, byte policy and a version ceiling below 40, try alternate streams at that ceiling. Skip this step if the ceiling exceeds the clean baseline by more than three versions. Retain the stricter of the requested and baseline correction floors. Within each level from H down, pool all eight masks per stream and rank by nominal margin descending, changed words ascending, stream order, then mask. Apply the same reserve and decoding requirements. Reject if none pass.

Export checks re-read the serialized PNG or reconstruct the generated SVG paths at native resolution. A failed size override raises an error without changing the grid. Regenerate at the intended size to search again. Only the native reader runs in each library. Agreement on development fixtures does not guarantee identical choices for arbitrary input or readability after external resizing, printing, glare or motion.

## Encoding policy

In default byte mode, both libraries begin with one UTF-8 byte segment. Only the fallback in step 8 may replace it with multiple segments or a different mode. When any payload byte exceeds 127, prepend ECI mode 0111 and assignment 26 as eight bits before the byte-mode header. Include those 12 bits when testing capacity. Keep ASCII unchanged. Preserve the supplied code points without normalization. To reproduce the source grid, match the segment sequence as well as the version, correction level and mask. Some readers may ignore ECI or fail to decode it. Choose `encoding` of `auto` for encoder-specific segmentation (Segno in Python and qrcode in JavaScript), which can improve numeric capacity.

### Alternate streams

In order, minimize encoded bit length over numeric, alphanumeric and byte modes, then over numeric and byte modes alone. Include mode and version-dependent count headers. Break ties by fewer segments and then lexicographically by the sequence of (mode indicator, exclusive end offset) pairs. Follow with two byte segments split at floor(k × length / 4) for k = 1, 2 and 3. Skip empty segments, the original single byte stream, duplicate paths and encodings that exceed capacity. Never rewrite the payload. The editable setting stores the requested policy and constraints so that reopening repeats selection.

### Diagnostics

Report the smallest per-block reserve across the three thresholds separately from the nominal margin. Count differing modules in the 5 × 5 alignment targets at the nominal threshold. Neither new measurement changes ranking. Four and six pixels per module including the quiet zone are sizing guides for screen placement. They do not certify readability.

## Public defaults

Use `data` for the encoded string and `imprint` for the optional visible design. Broadcast a single color across all lines. The defaults are black (#000000), a single white box, 16 pixels per module and a four-module border. See the [API examples](../README.md#shared-options).

For ordinary symbols skip overlay composition. Count candidate matrices as attempts. Store editable settings per the [design format](design.md). Selection may differ because each engine validates with its own decoder.
