# ImprintQR internal bitmap format · version 1

This is a private generated resource. The [pinned upstream BDF](../assets/fonts/Tiny5/SOURCE.md) is authoritative. Use [tools/font.mjs](../tools/font.mjs) to regenerate the resource. The conversion remains licensed under the SIL OFL 1.1. The Python package includes the compact resource and the matching license. JavaScript embeds the same JSON text.

## Document

A UTF-8 JSON object has three required properties. The generator emits compact JSON and one trailing newline. Readers ignore property order and insignificant whitespace.

| Property | Type | Meaning |
|---|---|---|
| formatVersion | integer | Layout revision, currently 1. Reject missing or unknown revisions. |
| version | string | The source font's BDF FONT_VERSION, such as "3.003". Preserve leading and trailing digits. |
| glyphs | array | One record per nonnegative Unicode encoding in source order. Duplicate encodings are invalid. |

The font release, bitmap layout, algorithm revision and editable image metadata version evolve independently. Adding a glyph alone does not change the bitmap layout. Changes to record positions or interpretation require a new layout version and corresponding readers. This format is never embedded in editable QR metadata.

## Glyph record

Each record is an integer array. Indices are zero-based. Widths, heights, placement and advances use font pixels. Each pixel occupies one QR module before rendering.

| Index | Field | Source and interpretation |
|---|---|---|
| 0 | code | BDF ENCODING. Unicode code point, including supplementary planes. Unencoded alternates are omitted. |
| 1 | advance | Horizontal DWIDTH. Add this to the pen position for the next glyph. |
| 2 | width | BBX width, 0–24 pixels in the current converter. |
| 3 | xOffset | Signed BBX horizontal offset from the pen to the left edge. |
| 4 | yOffset | Signed BBX vertical offset from the baseline to the bottom edge, positive upward. |
| 5 onward | rows | Top to bottom. Height equals the array length minus five and must equal BBX height. Zero-height glyphs can still advance the pen. |

The converter removes BDF right-hand byte padding. Each row is an unsigned integer smaller than 2 raised to the width. Pixel x, counting from the left, is set when bit (width − 1 − x) is one. Leading zeros are significant. Negative offsets and advance widths independent of the visible width are supported.

### Example

Tiny5 3.003 capital C, with the surrounding font abbreviated

```json
{"formatVersion":1,"version":"3.003","glyphs":[[67,5,4,0,0,7,8,8,8,7]]}
```

The five rows at width four are 0111, 1000, 1000, 1000 and 0111. The next pen position is five pixels to the right.

Run `node tools/font.mjs` from the repository root to verify the source hashes, regenerate in memory and compare with the committed resources. See the [format experiment](../experiments/bitmap-formats.md) for the choice of representation.
