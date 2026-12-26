# Phase 1 · Attendance and encoding checks

> Historical results reflect the settings tested at the time. See [current API defaults](../README.md#shared-options) for new projects.

The new byte option uses public Python qrcode and npm qrcode APIs. Original auto behavior is preserved. All data is synthetic. No student data or live form IDs are required.

- [Raw comparison](encoder-results.csv) covers six payloads at all four correction levels with mask zero. All 24 byte grids matched exactly. The four simulated form URLs span 140–652 bytes. Both auto encoders and byte mode needed the same minimum versions for those URLs. The numeric-heavy 340-byte case grew from JS auto version 12 to byte version 20 at H. Segno also chose version 20.
- Median of the 24 per-case medians (five fixed-mask builds each) was 5.21 ms for Segno and 5.81 ms for Python qrcode 8.3.1. This measures raw encoding and version selection only. Timings vary by machine.
- [Final overlays](attendance.csv) include three-line lettering, multiple colors, three clearing modes, Unicode and a long numeric suffix. All six Python results passed jsQR and all six JS results passed ZXing-C++ at six pixels per module. All six versions matched. Five mask choices differed, consistent with separate ranking profiles.
- The print sheet contains four Python designs at two sizes, including their quiet zones. All eight 300 dpi PDF crops decoded exactly. Physical testing is pending. Record phone, printer, lighting, attempts and legibility. Report failures separately for visible text and scanning.

Run from the root with Node 24, Python 3.12 and the project installed. Install reportlab and pymupdf for the sheet.

```sh
npm ci
npm run build
python experiments/phase1.py
python experiments/attendance.py
python experiments/print_check.py ImprintQR-Scan-Check.pdf
```

These scripts overwrite the experiment CSVs. The print generator reconstructs the first readable level for each saved Python version and mask. Keep the current default pending physical results and broader capacity testing.
