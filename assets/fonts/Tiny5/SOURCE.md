# Tiny5 Regular

Copyright 2026 The Tiny5 Project Authors. Distributed under the [SIL Open Font License 1.1](OFL.txt).

The canonical, unmodified [Tiny5.bdf](Tiny5.bdf) and [OFL.txt](OFL.txt) come from [Gissio/font_Tiny5](https://github.com/Gissio/font_Tiny5). See [pin.json](pin.json) for the exact revision, version and SHA-256 digests. Source paths are `fonts/bdf/Tiny5.bdf` and `OFL.txt`. Version 3.003 was evaluated against [2.003](../../../experiments/font-review.md).

## Distribution

The generated Python package resource `Tiny5.bitmap.json` is a format conversion by ImprintQR under the same OFL. It contains all Unicode-encoded glyphs, excluding unencoded alternates. Each row holds the Unicode value, horizontal advance, width, x and y offsets, then one integer per scanline in top-to-bottom order. Bit width−1 is leftmost. Height is the number of scanlines. The JS build embeds this same data. Both distributions include the matching copyright and license. The generated resource is committed so standalone Python builds require neither Node nor a network connection.

## Update process

From a clean checkout, pick a full commit ID from [upstream history](https://github.com/Gissio/font_Tiny5/commits/main/). Run the following from the repository root.

```sh
node tools/font.mjs --update FULL_40_CHARACTER_COMMIT_ID
node tools/font.mjs
npm run build
npm test
python -m unittest discover -s python/tests
python javascript/interop_test.py
```

Only the update command downloads a font. The script refreshes both upstream files, the pin and the Python resources. Review the upstream source and license changes before accepting new hashes. Verify the new glyphs and compare representative designs before committing. Build Python packages from a clean tree to avoid obsolete files in local setuptools build directories. If using manually verified upstream files, place them here and use `--local FULL_40_CHARACTER_COMMIT_ID`. No automatic tracking of the main branch occurs.

See the [internal bitmap specification](../../../specification/bitmap.md) and [format measurements](../../../experiments/bitmap-formats.md).
