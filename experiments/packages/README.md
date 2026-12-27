# Phase 3E.5e · Package comparison

Recommend one public path using the current resilient ranking in Studio, Python and JavaScript. Keep the first eligible mask as an internal benchmark. This recommendation values correction capacity and API simplicity. Fast is useful for Python batches and had a small clean-read advantage. The experiment does not establish a universal scan winner. No product defaults, packaging dependencies or public releases changed.

## What was tested

Built an isolated wheel and npm tarball with UTF-8 ECI 26 for non-ASCII byte-mode data. Used the installed wheel and the extracted browser bundle in headless Chromium 158.0.8127.0 on Linux. Used normal package defaults including automatic version and correction selection, centered text, scale 16 and four border modules. No native multi-reader selection or offsets. The [36 regression cases](../centered/README.md) include 18 Unicode payloads. The prior experiment fixed the correction level and starting versions, so absolute scan rates are not directly comparable.

| Median elapsed milliseconds (95th percentile) | Python fast | Python ranked | Chromium fast | Chromium ranked |
|---|---:|---:|---:|---:|
| Generate | 33.7 (103.7) | 50.3 (99.3) | 98.7 (147.6) | 100.0 (160.2) |
| Generate + PNG | 60.2 (120.3) | 74.2 (114.8) | 163.9 (215.6) | 159.7 (263.4) |
| Generate + SVG | 38.7 (106.6) | 55.9 (102.6) | 135.6 (185.4) | 133.8 (219.7) |

One warm-up per runtime, then two passes with profile order reversed. Each cell summarizes the 36 per-design averages using nearest-rank p95. Exports ran sequentially on the generated object, PNG first. Combined times add generation and the specified export only. Browser clocks exclude automation transfer. No cold startup, disk write, UI, download or mobile timing. The browser tail favors fast. The small median difference is within plausible noise. Total generation time for the Python set averaged 1.68 s fast versus 1.99 s ranked. The isolated Python ECI prototype rebuilds parity per mask, so remeasure after integration.

## Correctness and compatibility

- All 144 generated grids agreed with reference construction. Python and Chromium agreed on every selection, including across repeats. Eleven designs shared the same selection across profiles.
- All 288 first-pass PNG and SVG files matched the expected raster and decoded to the exact bytes and text with ZXing C++. SVG used CairoSVG. Both packages reopened the other's editable exports on five designs, both profiles and both formats, passing 40/40 destination and profile checks.
- In both packages the largest fitting Unicode byte input passed and one additional byte was refused for all 24 combinations of versions 1, 9, 10, 26, 27 and 40 with all four correction floors. These boundary checks used ordinary QR codes at scale 4.
- Ranking increased the weakest block's spare correctable words on 19 designs and tied on 17. It damaged fewer words on 25 and tied on 11. Both profiles retained at least one spare word per block. These are mathematical margins, not scan guarantees.

| [Reader panel](../compatibility/README.md) | Fast | Ranked |
|---|---:|---:|
| All 12 configurations at three clean sizes / 36 | 26 | 25 |
| Exact clean reads / 1,296 | 1,247 | 1,242 |
| Exact simulated reads / 6,912 | 5,031 | 5,086 |
| Exact 144-pixel simulated reads / 3,456 | 2,561 | 2,590 |
| Nonmatching returned results across both sets | 0 | 0 |

Both primary readers passed every clean check. Ranked won on simulated reads for 15 designs, tied on 11 and lost on 10. OpenCV and ArUco together accounted for 59 additional successes. Excluding both leaves a four-read disadvantage. Reader families overlap, and equal weighting does not represent phones in the field. No print or camera tests were run. The panel reads identical module grids once per profile and case at scales 4, 8 and 16 plus 16 matched transformations. Duplicate grids reuse results. CSV status strings follow the earlier panel.

## Reproduction

Use a clean checkout with the [panel setup](../compatibility/README.md) through copying readers.mjs, npm ci, Python 3.12, setuptools 84, wheel, CairoSVG 2.9.1, Playwright 1.62 and Chromium. Set CHROME to the executable if outside Playwright's installation. Run from the repository root with a fresh build/package-study directory.

```sh
for script in build benchmark limits grids verify report; do
  python experiments/packages/"$script".py || exit 1
done
```

The report runs from saved CSVs with standard Python. The build script modifies only isolated copies, instrumenting the pinned JavaScript encoder and extracting the Python reference encoder. These are research builds with existing development version numbers. Do not distribute them. Production work should handle ECI in maintained code, keep ASCII and automatic segmentation covered by regression tests, and specify how saved profile settings are read before removing a public option.
