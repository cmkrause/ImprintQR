# Phase 4I.4c · How many pixels does a QR module need?

**Use four captured pixels per module as a starting point for testing.** Three worked well under moderate blur but deteriorated sharply under stronger blur. Neither proposed target reached the predeclared 99% screen on both SDKs, in both natural groups and at both registrations. More pixels helped substantially on average, yet some individual images still failed at five. Keep selection 0.7 unchanged.

[Analysis plan](PLAN.md) · [Mobile scans](https://github.com/cmkrause/ImprintQR/actions/runs/52340975241) · [Exact reads and Wilson intervals](rates.csv) · [Paired tests](comparisons.csv)

![Exact read counts by resolution and blur for 100 fresh long links](density.svg)

## Sizing in practice

A module is one small square in the QR grid. For QR version v, the inner grid is 17 + 4v modules wide. The four-module border on each side brings that to 25 + 4v. For a target of p captured pixels per module, plan for at least **ceil(p × (25 + 4v)) pixels across the complete symbol**, including the white border. This is geometry. The choice of p is empirical.

| Version | With border | 3 px/module | 4 px/module | 5 px/module |
|---|---:|---:|---:|---:|
| 6 | 49 | 147 | 196 | 245 |
| 7 | 53 | 159 | 212 | 265 |
| 8 | 57 | 171 | 228 | 285 |
| 9 | 61 | 183 | 244 | 305 |
| 10 | 65 | 195 | 260 | 325 |

These are pixels **in the image reaching the reader**. A high-resolution export can still occupy too little of a distant camera frame. For a classroom slide, increase the physical footprint of the code, leave its border unobstructed and test from the back row. This study cannot convert the table into inches, viewing distances or a guaranteed minimum CSS width.

## Paired results

Each column below counts exact reads out of 100 fresh long URLs at the original registration. Blur is a Gaussian radius in output pixels.

| Target or width | Google 0.83 | Apple 0.83 | Google 1.20 | Apple 1.20 |
|---|---:|---:|---:|---:|
| 144 px | 62 | 89 | — | — |
| 192 px | 99 | 100 | — | — |
| 2.5 px/module | 46 | 97 | 0 | 0 |
| 3 px/module | 99 | 97 | 2 | 46 |
| 3.5 px/module | 99 | 100 | 80 | 91 |
| 4 px/module | 98 | 100 | 97 | 98 |
| 5 px/module | 97 | 100 | 98 | 100 |

| SDK | Change | Gains / losses | Difference in points (95% CI) | Holm p |
|---|---|---:|---:|---:|
| Google | 2.5 → 3 at 0.83 | 53 / 0 | +53 (43.0 to 63.0) | 1.11e-15 |
| Apple | 2.5 → 3 at 0.83 | 3 / 3 | 0 (−4.9 to 4.9) | 1 |
| Google | 3 → 4 at 1.20 | 95 / 0 | +95 (90.7 to 99.3) | 3.03e-28 |
| Apple | 3 → 4 at 1.20 | 52 / 0 | +52 (42.0 to 58.0) | 1.78e-15 |
| Google | 144 px → 3 px/module at 0.83 | 38 / 1 | +37 (27.0 to 47.0) | 4.37e-10 |
| Apple | 144 px → 3 px/module at 0.83 | 11 / 3 | +8 (0.7 to 15.3) | .115 |

The approximate interval and adjusted exact test can disagree, as in the final row. Use the planned adjusted tests for significance. The fixed-width comparisons cover moderate blur only. We did not establish that the pitch rule outperforms 192 pixels at moderate blur.

## Does the result hold when the grid shifts?

For each design we repeated selected conditions after shifting by half a pixel along both axes. [Counts](registration.csv) show why a single render can overstate reliability.

| Long links | Google first / shifted / both | Apple first / shifted / both |
|---|---:|---:|
| 3 at 0.83 | 99 / 97 / 97 | 97 / 94 / 91 |
| 4 at 0.83 | 98 / 98 / 97 | 100 / 100 / 100 |
| 3 at 1.20 | 2 / 2 / 0 | 46 / 41 / 18 |
| 4 at 1.20 | 97 / 96 / 96 | 98 / 100 / 98 |

For **attendance links**, both platforms returned 50/50 at four pixels per module at both tested blur levels and both registrations. The individual 95% Wilson interval for 50/50 is about 92.9–100%. At three pixels per module under stronger blur only 4/50 Google and 23/50 Apple reads succeeded at the first registration.

For the matched unlettered long links at 4 and radius 1.20 both platforms read 100/100. Google missed fresh imprinted case 3057 at all five moderate and three strong settings listed in [persistence.csv](persistence.csv), despite both of its corresponding controls passing. Previously troublesome 877, 1150 and 1318 behaved the same way. These are candidates for the next alignment and detection study. The six historical cases are excluded from the fresh rates.

## Separating density from payload length

Exact reads at radius 0.83 for the same 20 short payloads across versions, ordered 6, 7, 8, 9 and 10.

| SDK | 144 pixels | 3 px/module | 4 px/module |
|---|---|---|---|
| ML Kit | 20, 20, 19, 19, 11 | 20, 20, 18, 20, 20 | 20, 20, 18, 20, 20 |
| Vision | 20, 20, 20, 17, 17 | 20, 20, 20, 20, 19 | 20, 20, 20, 20, 20 |

At version 10, 144 pixels means only 2.22 pixels per module. Keeping the pitch constant largely removed the drop in the highest version. The remaining version 8 misses show that a sizing formula alone cannot predict individual outcomes.

## Decoder discrepancies

All 19,456 mobile checks returned either the exact destination or no result. In the supplementary panel, 55 results were nonmatches. [Replaying just the flagged observations](flags.csv) reproduced them all. The qrcode-reader adapter returned 54 altered strings, including 46 on plain controls and eight on imprinted short links in the controlled series. Some changed the hostname or path. ZXing-C++ identified a Micro QR symbol reading 260 within the blurred 3302v7 image at 2.5 pixels/module and radius 1.20. The intended content was a URL. Both mobile SDKs reported no read on that image. This is a false detection, not evidence that the generated destination changed. Count all nonmatches as failures.

The [12-reader panel](panel-counts.csv) illustrates how much reader choice matters. For 100 long links at 3 pixels/module and radius 0.83, the panel recorded 882 exact returns in 1,200 checks. At 5 pixels/module that rose to 1,091. ZXing-C++ and WeChat read all 100 at both sizes. The standard OpenCV detector went from 10 to 80. Reader configurations share code, and some are also used during generation. These counts cannot be treated as independent trials or weighted as phone market share.

## Design and limitations

* The [256 designs](cases.csv) use selection 0.7 with unchanged centering and artwork. There are 176 distinct payloads. The first 100 long links, 50 attendance links and 20 short links of their respective families starting at 4H generator index 3000 are fresh. Each short link is regenerated at versions 6–10 with level H. This holds text, colors, layout, payload and correction level constant, while the QR mask and block structure can vary. Six previously difficult cases are diagnostic only. Seed 492711 remains unused.
* [Source](frames.py) renders at eight pixels/module, then resizes with Lanczos, applies a deterministic fractional translation via bicubic resampling and applies the specified Pillow Gaussian blur in output pixels. Even radius zero includes resampling. Width rounds up to an integer. The exact displayed pitch may thus slightly exceed its target. The same translation is used across sizes and versions of a payload. Alternate registration shifts each axis half a pixel modulo one.
* Each platform received 9,728 shared PNGs, 38 per design. One cancelled Apple batch was rerun using the archived PNGs. Apple Vision used macOS and bundled ML Kit 17.3.0 ran on Android API 35 emulators. Both were QR-only tests. No physical cameras, displays or printers were measured. The 12-reader panel contributed a separate 116,736 checks. Repeated measurements stay separate.
* The primary comparisons use one pair per fresh long URL, exact two-sided McNemar tests and Holm adjustment across six tests. The intervals for differences are unadjusted approximate paired t intervals, omitted when the observed differences have no variance. Individual rates have Wilson intervals. Other comparisons are descriptive. A perfect finite sample cannot establish universal reliability.

## Reading and reproducing the data

[Apple](vision.csv), [Google](mlkit.csv) and [panel](panel.csv) filenames begin with case ID and QR version. The p and a prefixes denote original and alternate registration. Pitch and r (blur radius) are in hundredths. For example p300r83 is 3 pixels/module at radius 0.83. The w prefix is fixed total width at radius 0.83. The m controls restore the original unlettered grid at identical version, correction, encoding, mask and pixel transform. The panel strings follow the [4H order](../paired/README.md#reproduce) and must be read as text. 1 means exact, 0 no result including caught adapter errors, X a nonmatch. In [per-design outcomes](persistence.csv), moderate lists 3, alternate 3, 3.5, 4 and 5 at 0.83. Strong lists 4, alternate 4 and 5 at 1.2. Controls are m300r83 and m400r120. The last two columns give both registrations at the adjacent pitch.

From the repository root, use Python 3.12, NumPy 2.3.5 and SciPy 1.17 for the archived results. For fresh scans use the [4H setup](../paired/README.md#reproduce) and run the mobile workflow in density mode. Extract the CSVs under their artifact names, e.g. vision-0.csv. Only the optional commands repeat measurements.

```sh
export PYTHONPATH=python/src OPENBLAS_NUM_THREADS=1
d=experiments/density
# Optional regeneration
# python "$d/frames.py"
# for j in 0 1 2; do python "$d/frames.py" build/density$j "$j"; done
# python "$d/collect.py" panel build/density
# python "$d/collect.py" /path/to/extracted-files
# python "$d/inspect_flags.py"
python "$d/analyze.py"
python "$d/persistence.py"
python "$d/plot.py"
```
