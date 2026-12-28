# Phase 4I.4a–b · Can a better mask offset blur?

[Plan](PLAN.md) · [Cases](cases.csv) · [Development scores](development.csv) · [Paired comparisons](comparisons.csv) · [Other readers](panel-summary.csv)

**Keep selection 0.7.** The chosen rule recovered three historical misses, but introduced a new clean miss and failed to improve blur reliably. Giving the reader a larger image improved both platforms on new long links. No change to Studio or either generator.

The most useful comparison on Google was 84/150 at 144 pixels, 107/150 with perfect hindsight among eligible masks, and 148/150 with the original mask at 192 pixels. Even cherry-picking from all eight masks regardless of safety would only reach 128/150 at 144 pixels. [Exploratory ceilings](ceilings.csv) relax the margin requirement in stages without checking both library validators in the last two columns. Neither is a proposed policy.

## Frozen comparison

A mask changes the surrounding black and white pattern without changing the destination or the imprint. We tested all eight masks on the same version and correction level. Lettering, color, text background, line spacing, centering and the four-module border stayed fixed.

* Four previous ML Kit failures were kept separate as diagnostics.
* The first 100 other long URLs from Phase 4H were used for selection. No fresh-case outcomes entered the choice.
* The test set contained 150 new synthetic long URLs (107–192 bytes) and 50 new attendance links (85 bytes). These were drawn from unused indices starting at 1000 of the earlier generator. The separate Phase 4I.5 seed remains untouched.
* Python and JavaScript selection 0.7 agreed on all 304 original grids including color. All three 144-pixel baseline blur frames per design were checked pixel for pixel against the earlier simulation.

## Rules

[Scores](scores.csv) and [mask choices](choices.csv) were generated without SDK results. Of 2,432 candidates, 1,053 met all gates. At least the original nominal minimum spare correction capacity, one spare word in each block at all three ink thresholds and exact reads on ZXing-C++ and jsQR at 3, 4, 5, 6, 8, 10, 12 and 16 pixels per module were required. For 43 of the new 150 long links there was no eligible alternative.

| Rule | Quantity minimized |
|---|---|
| penalty | Existing QR visual penalty after drawing the imprint |
| edges | Adjacent dark-to-light or light-to-dark changes along rows and columns |
| blend | Sum of worst-block deficits after smoothing module luminance with separable weights [1,3,1] and [1,4,1] at cutoffs 112, 128 and 144 |
| misses | Failed exact reads across ZXing-C++ and jsQR on five blurred 144-pixel registrations, centered and shifted ±0.45 pixel in both axes |

Ties retain the current mask if possible, then prefer more spare capacity, fewer altered words and lower mask number. On development cases, rank rules by fewest new clean losses across the two SDKs, then greatest net blur improvement, then the table order. This ranks challengers even when none should ship. Structural and scan timing columns measure a parallel research harness, not browser generation latency.

| Development rule | ML Kit clean | Vision clean | ML Kit blur | Vision blur |
|---|---:|---:|---:|---:|
| Current | 100 | 100 | 66 | 95 |
| Penalty | 99 | 100 | 56 | 93 |
| Edges | 99 | 100 | 66 | 95 |
| Blend | 99 | 100 | 65 | 97 |
| Local decoder misses | 99 | 100 | 64 | 94 |

Each column is out of 100. All four challengers introduced one clean loss, so the net gain of one blurred read across the platforms advanced blend. The local decoder rule needed ten extra reads per eligible mask, with no development advantage.

## Fresh results

The selected blend rule changed 63 of 150 long-link masks. It passed two previously missed clean ML Kit cases but lost another (ID 1599), moving from 147 to 148 exact reads. Vision stayed at 150. No SDK returned nonmatching content anywhere in this study.

| Blurred long URLs | ML Kit | Vision |
|---|---:|---:|
| Imprinted 144 px, current | 84/150 (56.0%) | 139/150 (92.7%) |
| Imprinted 144 px, blend | 75/150 (50.0%) | 143/150 (95.3%) |
| Matched plain 144 px | 140/150 | 147/150 |
| Ordinary 144 px | 134/150 | 140/150 |
| Imprinted 192 px, current | 148/150 (98.7%) | 150/150 (100%) |
| Imprinted 240 px, current | 148/150 (98.7%) | 150/150 (100%) |
| Matched plain 192 px | 149/150 | 150/150 |
| Ordinary 192 px | 150/150 | 150/150 |

| Change from current at 144 px | Gains / losses | Difference in points (approx. 95% CI) | Holm p |
|---|---:|---:|---:|
| ML Kit, blend | 5 / 14 | −6.00 (−11.68 to −0.32) | .127 |
| Vision, blend | 6 / 2 | +2.67 (−1.05 to +6.38) | .289 |
| ML Kit, 192 px | 64 / 0 | +42.67 (+34.66 to +50.67) | 4.34e-19 |
| Vision, 192 px | 11 / 0 | +7.33 (+3.11 to +11.55) | .00293 |

The intervals use a different approximation from the exact tests and do not account for multiplicity. In particular the nominal ML Kit blend interval excludes zero but the exact test does not reject even before adjustment (p = .0636). The planned tests support the size benefit on both SDKs. The study did not test equivalence with plain codes at 192.

On the 50 new attendance URLs, both SDKs read every current image clean and at all three tested blur widths. Blend lost one Google blur read. Across the supplementary panel on long links, current masks produced 1,164/1,800 exact reads at 144, 1,411 at 192 and 1,517 at 240. Blend scored 1,158 at 144. The two SDKs’ plateau at 192 does not extend to every reader.

At 144 px Google read 41/41 of versions 6–7 but only 43/109 of versions 8–10. This descriptive split includes differences in text, content and correction. Next vary pixels per module, blur radius, registration and projector distance independently. Test versions 7–10 near the observed transition. Keep 192 as a studied width, not a universal minimum.

## Diagnostic cases

| Historical ID | Current mask | Blend | Masks eligible and clean on both SDKs |
|---|---:|---:|---|
| 142 | 0 | 0 | 4, 7 |
| 811 | 1 | 0 | 0, 2, 3, 5, 6, 7 |
| 877 | 4 | 0 | 0, 6 |
| 910 | 7 | 0 | 0, 2, 3 |

The four original misses repeated on ML Kit and none on Vision. Blend rescued the last three clean cases. Neither 192 nor 240 rescued all four under blur. The stricter mask list here also preserves the original nominal spare capacity.

Fresh IDs 1150 and 1318 failed ML Kit clean and under blur even at 192 and 240. Both are version 8 L, mask 1. On both, all seven other masks read cleanly in ML Kit. For 1150 the current mask has four spare words and each alternative has one or two, so none met our no-loss criterion. These are useful regression cases for alignment and pattern detection research. They do not justify banning mask 1.

## Measurement and limits

[ML Kit](mlkit.csv) used bundled 17.3.0 on an Android API 35 emulator. [Apple Vision](vision.csv) used revision 4 on Intel macOS 15.8.3 with QR-only detection. Both received the same PNGs from the [main run](https://github.com/cmkrause/ImprintQR/actions/runs/52332862266). GitHub cancelled one queued Mac job. The [replay](https://github.com/cmkrause/ImprintQR/actions/runs/52335904776) used that shard's original archive. Each platform supplied 6,688 checks. Clean uses four pixels per module. Blur uses Lanczos resizing, a deterministic subpixel shift and a Gaussian radius of 0.83 output pixel. Width includes the border. We kept that radius constant to ask what happens when the reader sees more pixels across the same design. Upscaling a previously blurred file cannot restore lost detail.

I denotes the current imprinted grid, N a default Python qrcode symbol, M the unlettered underlying grid. N can have different dimensions. M keeps the same version, correction, encoding and mask. Comparisons use the imprinted 144-pixel result as the blur baseline. The row named best counts whether any eligible mask succeeded separately for each reader and condition. It uses the outcomes themselves and is an upper bound, never a deployable rule.

The unit of analysis is one destination per SDK. Exact two-sided McNemar tests compare discordant outcomes. Holm correction covers the four planned comparisons on 150 new long links. Intervals are approximate unadjusted 95% paired t intervals in percentage points, blank for constant differences. A tie in a finite sample cannot establish universal parity. Attendance, multiple alternative rules, the 240-pixel arm, [density breakdown](density.csv) and other readers are exploratory. No estimates represent physical camera scan rates.

[Supplementary reads](readers.csv) use the [4H reader order](../paired/README.md#reproduce). Treat the strings and eligible mask lists as text. 1 means exact, 0 no result including caught errors, X nonmatch and E OpenCV error. The 12 configurations are correlated and include the two eligibility validators. They were never used to select the winning rule. The 46 nonmatches in this panel all came from qrcode-reader on unlettered controls. They count as failures.

## Reproduce

Use a disposable checkout with the [4H dependencies](../paired/README.md#reproduce) and repository build, including the Node reader adapters. Run the mobile workflow in masks mode. Extract each CSV under its artifact name, for example mlkit-0.csv. A single replay artifact already contains its numbered CSV. The combined data are tracked so the last four commands can run without repeating cloud scans.

```sh
export PYTHONPATH=python/src OPENBLAS_NUM_THREADS=1
d=experiments/mask-blur
python "$d/study.py" build/input0 0
python "$d/study.py" build/input1 1
python "$d/verify.py"
python "$d/score.py"
python "$d/readers.py" build/input0 build/input1
# Optional for fresh SDK observations
# python "$d/collect.py" /path/to/extracted-files
python "$d/report.py" --development
python "$d/report.py"
python "$d/supplement.py"
python "$d/bounds.py"
```
