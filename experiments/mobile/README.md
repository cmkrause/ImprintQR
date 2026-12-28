# Phase 4I · Mobile readers and cross-language consistency

[Study plan](PLAN.md) · [Frozen 4H inputs](../paired/) · [SDK run](https://github.com/cmkrause/ImprintQR/actions/runs/52321127016) · [Follow-up probes](https://github.com/cmkrause/ImprintQR/actions/runs/52322196248)

## 4I.1 · Four Google misses

ML Kit reproduced all four original misses in two fresh runs at four pixels per module. Each unlettered counterpart passed. We kept the original grid size, correction, mask, background, lettering and colors, then restored the 5 × 5 central alignment pattern alone. The reverse experiment retained only changes in that pattern and restored the rest of the symbol. These deliberately incomplete imprints were diagnostic controls and are never exported by the generator.

| ID | Original text | Original mask | Restore alignment | Only alignment changed | Other masks read by Google |
|---|---|---:|---|---|---:|
| 142 | GET / INFO | 0 | Pass | Pass | 7 of 7 |
| 811 | GEOG / 001 | 1 | Pass | Pass | 7 of 7 |
| 877 | CHECK / IN | 4 | Miss | Pass | 6 of 7 |
| 910 | TEST | 7 | Pass | Pass | 7 of 7 |

Changing the alignment marker alone was insufficient to reproduce any of the four failures. On three designs it mattered in combination with the surrounding data changes. On 877 those data changes alone were sufficient. Its original image failed at all seven scales (2, 3, 4, 5, 6, 8 and 12 pixels/module), yet adding three white pixels to **each side** of the four-pixel/module raster made it readable. Padding never rescued 142 in eight attempts. These outcomes are consistent with sensitivity to pixel registration or image processing inside the reader. They do not identify a specific internal operation.

Changing only the ink to black rescued 811 and 910 at their original masks. Switching only the background to Outline rescued 811, 877 and 910. Neither is a reliable remedy. Keeping the exact artwork and changing the QR mask is the more promising direction.

After also requiring [both platform reads, both library validators at eight sizes and three structural margin checks](masks.csv), the passing alternatives were masks 1–7 for 142, 0/2/3/5/6/7 for 811, 0/6 for 877 and 0–6 for 910. Each had an option retaining at least the original nominal margin. These are retrospective successes selected on the same images. The generator cannot know these results in advance. No per-case overrides were added.

## 4I.2 · Identical grids across implementations

[Case 245](trace.csv) used orange 2027 on a Lines background. Both libraries could construct version 3 H mask 3. At three pixels per module ZXing-C++ missed it and jsQR passed it. At seven other scales both passed. The original candidate had one spare correctable word at the nominal threshold, falling to zero when orange was classified as dark. This demonstrates a weakness in the estimate without proving what happened inside ZXing-C++.

[Selection 0.7](../../specification/algorithm.md) requires one spare word at luminance cutoffs 96, 128 and 160. The ±32 range is an engineering choice to check sensitivity to midtone ink. It was introduced after the 4H disagreement and was not selected by optimizing SDK results. The nominal score still sets rank. Only distinct classifications require additional work. No letters are recolored, erased or moved. Both validators still run in their respective libraries. Both now select version 5 H mask 2 with at least four spare words across thresholds and exact reads at all eight scales.

* [1,000/1,000](parity.csv) matching version, correction level, mask and RGBA grids, up from 999/1,000. [288/288](historical.csv) earlier development and holdout requests also matched. Different native readers can still disagree on other inputs.
* Compared with 0.6, 13 Python selections and 14 Studio selections changed. Eleven Studio grids grew. At fixed output width this can shrink the visible lettering, so keep the pixels per module constant where possible. Constraints such as maximum version can now reject some borderline designs.
* Across the [14 changed Studio grids](changed.csv), the 12-reader panel recorded 155 → 165 exact clean reads out of 168 and 508 → 589 out of 672 stressed reads. Some individual readings worsened. These are selected cases, not independent evidence of population improvement.
* Google read 14/14 clean before and after, and 54/56 → 55/56 stressed. That extra read was case 245, where Python already used the revised grid. Replacing changed outputs in the 4H Python sample leaves Google at 996/1,000 clean and 3,905/4,000 stressed. The original four Google misses are unchanged.

* Vision read 14/14 clean in both versions and 55/56 → 56/56 stressed. Substituting just the revised grids in the original Python sample gives 1,000/1,000 clean and 3,983/4,000 stressed. These substitutions reuse unchanged observations. They are separate from the baseline tests below.

## 4I.3 · Paired stress results

**The practical difference depends on the reader.** Vision's ordinary comparison stayed within the earlier one-point tolerance. ML Kit lost more than one point even at the upper limit of the interval. Both returned exact text or no result on every main trial.

| SDK | Control | Imprinted | Control reads | Difference in points (95% CI) | Holm p |
|---|---|---:|---:|---:|---:|
| Vision | Ordinary | 3,982/4,000 | 3,985/4,000 | −0.075 (−0.339 to +0.189) | .578 |
| Vision | Matched | 3,982/4,000 | 3,989/4,000 | −0.175 (−0.322 to −0.028) | .039 |
| ML Kit | Ordinary | 3,905/4,000 | 3,971/4,000 | −1.650 (−2.191 to −1.109) | 9.25e-9 |
| ML Kit | Matched | 3,905/4,000 | 3,971/4,000 | −1.650 (−2.173 to −1.127) | 3.55e-9 |

The small Vision difference against the matched control reached the planned significance threshold but depends on just nine destinations with different scores (one win and eight losses). An exploratory two-sided [exact sign test](sign.csv) yields .0391 before adjustment and .0781 after applying Holm across the four sign tests. Treat the evidence for this small effect cautiously.

| Simulation | Vision I | Vision N | ML Kit I | ML Kit N |
|---|---:|---:|---:|---:|
| Resize | 99.9% | 100% | 99.3% | 99.7% |
| Blur | 98.6% | 98.9% | 92.3% | 98.0% |
| Perspective | 99.9% | 99.7% | 99.5% | 99.5% |
| Noisy JPEG | 99.8% | 99.9% | 99.4% | 99.9% |

**Where to investigate next.** Blur accounted for 57 of the 66 net extra ML Kit misses against ordinary QR. Within the 185 long URLs alone, blur cost 50 extra reads (62.16% vs 89.19%). Short links passed every imprinted stress check on both platforms. On 212 attendance links Vision read 100% in both arms and ML Kit read 98.82% with text vs 100% ordinary. [Subgroups](groups.csv) are exploratory, with percentages by family, line count and background. Length, grid density and design can vary together. Try predicting good masks under blur while keeping lettering fixed, and compare larger output sizes before tuning placement.

The [successful Vision replay](https://github.com/cmkrause/ImprintQR/actions/runs/52324195272) used revision 4 on Intel macOS 15.8.3 after queued Apple jobs were cancelled. It used the original shared inputs. No macOS 26 results are included.

### Scope

We rendered selection 0.6 once per input on Linux, verified the selected parameters against 4H, then supplied identical PNGs to the two platforms. For each of 1,000 payloads we compared ImprintQR (I), ordinary qrcode (N) and the original grid without lettering or clearing (M). All four [simulations](../resilience/sweep.py) use 144 pixels including the border and matched registration. Indices 8, 9, 10 and 15 correspond to resize, blur, perspective and noisy JPEG.

The [statistical table](contrasts.csv) uses equal-weight exact returns per payload. Overall tests use paired t intervals and two-sided tests across 1,000 differences with Holm correction over four tests. Intervals are ordinary 95% intervals in percentage points. Wins and losses count payloads. Individual conditions use exploratory exact McNemar p-values. Each SDK contributed 12,000 main reads, 361 initial probes and 236 follow-up checks. Only the 12,000 enter the main estimates. The historical sample has been examined previously. Seed 492711 remains unused.

These tests use static images, QR-only detection, Apple Vision on macOS and bundled Google ML Kit 17.3.0 on an Android API 35 emulator. They cannot measure autofocus, real camera pipelines, lighting, motion or presentation distance. Neither SDK result establishes success rates for a specific phone's Camera app.

## Reproduce

Use the [4H environment](../paired/README.md#reproduce) and build the JavaScript workspace. The [workflow](../../.github/workflows/mobile.yml) pins the baseline Python source. If Apple runners are unavailable, [replay Vision](../../.github/workflows/vision-replay.yml) with both fresh run IDs while their input artifacts remain available (one day). Run the mobile workflow in stress mode for shards 0–3 and probes mode for shard 4. Save each extracted CSV under its artifact name with the .csv extension, for example mlkit-0.csv. Archived [ML Kit](mlkit.csv) and [Vision](vision.csv) files already combine all five shards. A status of 1 means exact, 0 means no result and X denotes a nonmatching or multiple result. The workflow checks file coverage. Analysis rejects processing errors.

```sh
export PYTHONPATH=python/src OPENBLAS_NUM_THREADS=1
d=experiments/mobile
# Optional for newly downloaded SDK artifacts
# python "$d/collect.py" /path/to/extracted-files
python "$d/analyze.py"
python "$d/diagnose.py"
python "$d/groups.py"
python "$d/masks.py"
python "$d/trace.py"
python "$d/parity.py"
python "$d/parity.py" --historical
python "$d/changes.py"
python "$d/update.py"
```

The parity script uses source from this revision for selection 0.7. Historical row numbers index development then holdout in file order. Reader strings in changed.csv use the 4H order. In masks.csv the validator strings use scales 3, 4, 5, 6, 8, 10, 12 and 16. Read those columns as text. Reproduce the original 4H generation at its linked commit.
