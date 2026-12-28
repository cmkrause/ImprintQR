# Phase 4H · Does lettering affect scanning?

**Yes.** Removing the letters and their background from the very same symbol increased exact reads from 98.00% to 98.73% on clean images and from 82.56% to 89.83% in small-image simulations. The practical comparison with a different encoder looked better on clean images because of how some readers handled international text. These results do not establish that lettering is as reliable as ordinary QR across uses.

[Plan committed before scanning](https://github.com/cmkrause/ImprintQR/commit/ccffbed9bc8483d17f2acb6721a4f84880dc8946) · [Selection 0.6 source tested](https://github.com/cmkrause/ImprintQR/tree/b2f7ec2ff56b39955b13ac81bd8c201d77bc526d) · [All paired estimates](contrasts.csv) · [Reader counts](counts.csv)

![Differences in exact reads with 95% confidence intervals](differences.svg)

## Results

Each row compares the same 1,000 destinations. Differences are imprinted minus plain in percentage points. Positive values favor lettering.

| Image | Plain control | Imprinted | Plain | Difference (95% CI) | Two-sided p |
|---|---|---:|---:|---:|---:|
| Clean | Ordinary (N), primary | 98.00% | 96.47% | +1.53 (+1.05 to +2.02) | 9.85e-10 |
| Clean | Same underlying grid (M) | 98.00% | 98.73% | −0.73 (−1.02 to −0.44) | 7.58e-7 |
| Clean | Plain ImprintQR (P) | 98.00% | 99.39% | −1.39 (−1.72 to −1.06) | 6.66e-16 |
| 144 px | Ordinary | 82.56% | 89.16% | −6.60 (−7.21 to −5.99) | 1.81e-83 |
| 144 px | Same underlying grid | 82.56% | 89.83% | −7.27 (−7.68 to −6.85) | 7.16e-172 |
| 144 px | Plain ImprintQR | 82.56% | 93.59% | −11.03 (−11.56 to −10.49) | 2.29e-211 |

The primary comparison passed both planned thresholds. Its lower bound exceeded −1 point for practical noninferiority and zero for superiority. That applies only to this reader panel and input mix. Even the clean matched-grid interval extends just below −1, so we cannot rule out a loss larger than our chosen tolerance there.

* **Encoding matters.** On 176 Unicode inputs the clean result was 98.72% vs 87.07% for ordinary codes. All 251 ordinary clean nonmatches came from those inputs (75 ZBar, 176 nuintun). This is consistent with differences in UTF-8 signaling, including ImprintQR's explicit ECI. The comparison did not isolate ECI alone. Across 824 ASCII inputs the result reversed to 97.85% vs 98.47% (−0.63 points, CI −1.06 to −0.19, p = .0048).
* **Web links.** Across all 598 URLs the clean comparison was 97.60% vs 98.52% (−0.92 points, CI −1.46 to −0.38, p = .00085). At 144 pixels it was 78.76% vs 87.33% (−8.56 points, CI −9.24 to −7.89).
* **Attendance links.** Across 212 destinations, clean reads reached 98.23% vs 98.51% (CI for difference −1.05 to +0.50, p = .483). This is inconclusive for parity. At 144 pixels the rates were 81.33% vs 88.34%. Longer URLs also struggled. Test the actual slide from the back of the room.
* **Size and reader choice matter.** The ordinary-control gap was −4.79 points after resizing, −9.59 with blur, −7.07 with perspective and −4.96 with noisy JPEG. Omitting the two related OpenCV detectors (standard and ArUco) after seeing the results reduced the pooled deficit to −0.73 points (CI −1.30 to −0.16). WeChat remained in this sensitivity analysis. Two-line labels had a larger observed deficit than one-line labels (−9.82 vs −3.44). Labels and grid sizes varied, so this does not isolate line count.
* **Unanimity.** All 12 readers returned the original content on 818 imprinted, 697 ordinary, 871 matched and 940 plain ImprintQR clean images. Comparing imprinted with ordinary, 251 destinations passed unanimously only with lettering and 130 only without (exact McNemar p = 5.68e-10). Against the matched grid those counts were 50 and 103 (p = 2.20e-5). No imprinted check among 60,000 was flagged as a nonmatch. A missed read still counts as failure.

## Design and interpretation

[1,000 unique synthetic inputs](destinations.csv) included 201 short links, 212 attendance links, 185 long links, 226 text strings and 176 international strings. The seeded draw used 12 labels, six colors per line to choose from, 504 single-line and 496 two-line designs, with 336 Block, 337 Lines and 327 Outline backgrounds. All generated successfully. No inputs were replaced. Seed 492711 remains reserved.

* **I** uses Python ImprintQR defaults with text. **N** uses Python qrcode defaults, automatic segmentation, version and mask, correction level M. This measures the full practical difference between generators.
* **M** restores the underlying modules, retaining encoding, version, mask and correction. This isolates the impact of the imprint and whitespace on grids selected for lettering.
* **P** is an exploratory fourth arm added after the first results. Calling imprintqr.generate(data) without text lets the library choose its own plain grid.

All have four white border modules. Clean rasters have four pixels per module, so total size varies (median version 5 imprinted vs 3 ordinary). At equal width, denser grids get fewer pixels per module. We used [simulation](../resilience/sweep.py) indices 8, 9, 10 and 15 at 144 pixels including border with the same seed per pair (930000 + ID). These are controlled challenges, not estimates of typical phone conditions.

For each destination we averaged exact returns over 12 configurations for clean and 48 for stress. Two-sided paired t tests and 95% t intervals use the 1,000 within-destination differences. Binary outcomes use exact two-sided McNemar tests on discordant pairs with approximate paired t intervals. Zero observed variation gives no evidence of universal certainty. Only clean I versus N was primary. Other comparisons are secondary or exploratory without multiplicity correction. The 240,000 checks are correlated. Readers receive equal weight regardless of market share, some share code, and ZXing-C++ and jsQR also serve as library validators. Intervals describe sampling inputs under this design, not uncertainty about future devices.

### Studio parity

[Module-by-module comparison](parity.csv) of the built JavaScript package against Python found identical RGBA grids for 999 inputs. ID 245 selected version 3 H mask 3 in JavaScript vs 5 H mask 2 in Python. An extra check of that JavaScript raster returned 11/12 clean vs 12/12 for Python. The tables retain the original Python outputs. Browser rendering and camera capture require separate testing.

## Reproduce

Read [reads.csv](reads.csv) and [plain.csv](plain.csv) as text. Each 60-character field contains clean, resize, blur, perspective and JPEG blocks of 12, in order ZXing-C++, ZBar, OpenCV, ArUco, WeChat without external models, Java ZXing, jsQR, ZXing JS, nuintun, qr, qrcode-reader and Quirc. 1 means exact, 0 no result including caught JS errors, X a nonmatching result including decoding or multiplicity problems, E a caught OpenCV error. X need not imply a wrong URL. [Discordance counts](discordance.csv) aggregate checks, distinct from paired statistical units.

From the repository root use Python 3.12 on Linux with the [compatibility setup](../compatibility/README.md) through the readers.mjs copy step, OpenJDK 21, libzbar and Node 24. Run the first block to analyze saved reads.

```sh
export PYTHONPATH=python/src OPENBLAS_NUM_THREADS=1
python -m pip install scipy==1.17.0
d=experiments/paired
python "$d/report.py"
python "$d/plot.py"
```

For fresh measurements in a disposable checkout, move the saved reads first because run.py resumes partial runs.

```sh
mv "$d/reads.csv" "$d/reads.original.csv"
python "$d/run.py"
python "$d/plain.py"
python "$d/report.py"
python "$d/plot.py"
npm ci && npm run build
python "$d/fixtures.py" build/paired
python "$d/parity.py" build/paired
```

## Platform checks

The [separate workflow](../../.github/workflows/paired.yml) runs [Apple Vision](https://developer.apple.com/documentation/vision/vndetectbarcodesrequest) on macOS and [Google ML Kit](https://developers.google.com/ml-kit/vision/barcode-scanning/android) 17.3.0 on an Android API 35 emulator. Each uses QR-only detection on the 3,000 clean I, N and M images and compares returned strings with the exact original. [Run and CSV artifacts](https://github.com/cmkrause/ImprintQR/actions/runs/52234952420). These checks are outside the 12-reader panel.

Neither [Apple's Camera instructions](https://support.apple.com/en-us/102680) nor [Google's Pixel instructions](https://support.google.com/pixelphone/answer/16561572?hl=en) establish that these developer APIs reproduce the camera apps. Test actual devices at matched physical sizes, under normal and challenging conditions, including projector, print and screen. Randomize presentation order and record first-read success, time to read and exact content.

| Clean platform test | Imprinted | Ordinary | Matched grid | Exact McNemar p vs either |
|---|---:|---:|---:|---:|
| [Vision revision 4, macOS 15.8.3](vision.csv) | 1,000/1,000 | 1,000/1,000 | 1,000/1,000 | 1 (no discordant pairs) |
| [ML Kit on Android](mlkit.csv) | 996/1,000 | 1,000/1,000 | 1,000/1,000 | .125 |

No platform returned a nonmatching value or reported a processing error. ML Kit returned no result for imprinted IDs 142 and 877 (attendance) and 811 and 910 (long links). All four matched-grid counterparts passed. Preserve these IDs as regression cases. The tests are exploratory. Four losses and zero wins are insufficient to reject equal success at 5%. Vision’s perfect sample does not guarantee perfect future results.

Run `python experiments/paired/platforms.py` to regenerate [paired counts and p-values](platforms.csv) from the archived CSVs. For fresh platform outputs run the QR platform comparison workflow, extract both CSVs into this directory in a separate checkout, then rerun the analysis.
