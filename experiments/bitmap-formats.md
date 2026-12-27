# Tiny5 storage comparison

Keep [versioned JSON](../specification/bitmap.md) for the production readers. All three representations round-trip the same 4,044 records including their code points, metrics and rows. The binary prototype wins on size. JSON avoids a custom binary decoder, reads faster in this trial and costs about 6.1 KiB more in a gzip-compressed browser string.

## Measurements

Run `node experiments/bitmap-formats.mjs` from the repository root with Node and X.Org bdftopcf available. The measurements below used Node 24.24.0 and bdftopcf 1.1 on Linux. Sizes are bytes. Time is the median of 31 in-memory decodes after four warmups, in milliseconds, on one machine.

| Representation | Raw | Gzip | JS literal | Gzip JS literal | Decode ms |
|---|---:|---:|---:|---:|---:|
| JSON v1 | 119799 | 26020 | 119810 | 26039 | 0.794 |
| PCF with code map | 134411 | 57381 | 179218 | 65641 | 2.203 |
| Binary prototype | 34842 | 16488 | 46458 | 19761 | 1.126 |

Gzip uses level 9. The literal is a quoted JSON string or quoted base64 for binary data. This isolates font payloads. It excludes decoder code, library code and compression interactions with surrounding JavaScript. Timing starts from an in-memory Buffer and ends with integer record arrays. It excludes base64 decoding, file I/O, expanding rows into pixels, QR generation and browser startup. Python timings were not measured. Re-run on target hardware before relying on timing differences.

## Scope and trade-offs

* The stock converter rejects the unmodified 3.003 BDF. It reports excessive encodings for the 400 supplementary-plane characters and an inconsistent record count. The file declares 4,044 characters and also contains 73 unencoded alternates. The experiment omits these alternates, assigns dense indices and compiles with one-byte row padding and most-significant-byte/bit order. The resulting PCF alone is 130,332 bytes. The additional 4,079 bytes restore the original code points and identify the version. A plain PCF reader would see remapped indices. The experimental reader handles only this particular PCF layout.
* Both binary cases use a four-byte identifier and revision, a zero-terminated font version, a big-endian 32-bit count and unsigned base-128 deltas of ordered code points. The custom prototype stores advance, width, height and two biased four-bit offsets in four bytes per character. Rows are concatenated most-significant-bit first and padded at the end of each character. Its bounds are checked for this font. More general typefaces might exceed those bounds.
* The experimental decoders are limited to trusted fixtures. Neither is included in production. No PCF installation is needed for ordinary builds or use.
