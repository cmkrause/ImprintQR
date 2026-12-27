# Editable design format 1

Native PNG and SVG exports embed one UTF-8 JSON object unless metadata is disabled. No sidecar, rendered matrix, selected version, mask, score or search history is stored. The visible image is the record of the exact pattern.

* PNG uses uncompressed iTXt with keyword `ImprintQR`, empty language and translated keyword.
* SVG uses a single `<metadata id="imprintqr">` element containing standard base64 of the JSON. Only the generated SVG syntax is supported. SVG markup is never inserted into Studio.
* The reader accepts exports up to 16 MiB and settings up to 64 KiB. Reopening extracts settings and runs the current algorithm. It does not authenticate the source or check the input artwork against its metadata. Always inspect the restored destination. No links are followed.

Example settings

```json
{
  "format": "imprintqr",
  "formatVersion": 1,
  "algorithmVersion": "0.4",
  "data": "https://example.com",
  "imprint": {
    "type": "text",
    "font": "Tiny5",
    "fontVersion": "3.003",
    "text": ["MENU"],
    "colors": ["#0055aa"],
    "background": "outline"
  },
  "profile": "fast",
  "encoding": "byte",
  "minVersion": 1,
  "maxVersion": 40,
  "minErrorCorrection": "L",
  "scale": 16,
  "border": 4
}
```

Use null for an absent imprint. Imprint colors are normalized six-digit hexadecimal, one per line. The algorithm revision records the exporter’s selection rules. It never forces a historical implementation. Loading can fail when a decoder cannot validate the requested design under its original constraints.

The optional fontVersion field records the Tiny5 revision used to create the export. Older files without it remain readable. Reopening always uses the currently bundled font.
