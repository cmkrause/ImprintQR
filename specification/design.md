# Editable design format 2

Native PNG and SVG exports embed one UTF-8 JSON object unless metadata is disabled. No sidecar, rendered matrix, selected version, mask, score or search history is stored. The visible image is the record of the exact pattern.

* PNG uses uncompressed iTXt with keyword `ImprintQR`, empty language and translated keyword.
* SVG uses a single `<metadata id="imprintqr">` element containing standard base64 of the JSON. Only the generated SVG syntax is supported. SVG markup is never inserted into Studio.
* The reader accepts exports up to 16 MiB and settings up to 64 KiB. Reopening checks the original QR destination against the settings before running the current algorithm. It does not authenticate the creator, certify link safety or compare every styling detail. Always inspect the restored destination. No links are followed.

Example settings

```json
{
  "format": "imprintqr",
  "formatVersion": 2,
  "algorithmVersion": "0.6",
  "data": "https://example.com",
  "imprint": {
    "type": "text",
    "font": "Tiny5",
    "fontVersion": "3.003",
    "text": ["MENU"],
    "colors": ["#0055aa"],
    "background": "outline"
  },
  "encoding": "byte",
  "minVersion": 1,
  "maxVersion": 40,
  "minErrorCorrection": "L",
  "scale": 16,
  "border": 4
}
```

Readers accept revisions 1 and 2. Revision 1 profiles are ignored during regeneration. Both revisions require the original destination verification described below. New exports always use revision 2 and omit the former profile field.

Use null for an absent imprint. Imprint colors are normalized six-digit hexadecimal, one per line. The algorithm revision records the exporter’s selection rules. It never forces a historical implementation. Loading can fail when a decoder cannot validate the requested design under its original constraints.

The optional fontVersion field records the Tiny5 revision used to create the export. Older files without it remain readable. Reopening always uses the currently bundled font.

## Import verification

* Accept original single-symbol exports only. PNG verification supports square 8-bit RGB non-interlaced images up to 8192 pixels per side with the original IHDR, editable iTXt, IDAT and IEND structure. Check chunk lengths and CRCs. Python reads pixels with Pillow. JavaScript reverses PNG filters and bounds the verification raster by sampling large images down to at most 1536 pixels per side.
* SVG verification accepts the exported square header, metadata, white rectangle and colored unit-square path grammar. The verifier reconstructs the original modules in order, independently of the stored generation settings. Unsupported markup and grids larger than 1536 modules including margins are rejected. SVG script, styles, transforms and external resources are never executed.
* Compare decoded text exactly, without URL normalization. ZXing-C++ and jsQR can differ, particularly with very small or damaged symbols. This check assumes a single QR. It cannot guarantee how other scanners interpret a composite image.
* Reject a decoded mismatch even when recovery is requested. When a supported image cannot be decoded, the caller may explicitly recover settings. Regenerated output still undergoes its own clean decode check. Never treat recovery as validation of the original.
