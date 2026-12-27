# Phase 3E.5 · Reserved validation results

The primary candidate met the [predeclared criteria](../performance/validation-plan.md) on both primary readers. The evidence supports the strict checks and recovery policy. It does not establish that ranking beats the first eligible mask. A third reader found two reproducible exceptions. Investigate those before recommending release.

The 72 previously reserved designs are now evaluation history. The tested source was e0f53408be1ee4ffa936b8423ca43c282fa7f750, with legacy fast at 5a571f855edd014c5863effd8d14a04d57e4ceae. No design was dropped, no settings were tuned, and no production code changed.

## Clean checks

Both libraries generated all 72 designs for each profile. They agreed on every version, correction level, mask and RGB grid within a profile. All required foreground and white background pixels matched. No export was refused. Both strict profiles passed every check below. Only the exploratory diagnostics include scales 1 and 2.

| Per profile, across both implementations | Legacy fast | Strict fast | Strict resilient |
|---|---:|---:|---:|
| Exact at scales 3–16 | 8,048/8,064 | 8,064/8,064 | 8,064/8,064 |
| Exact at scales 1–2 | 1,136/1,152 | 1,152/1,152 | 1,152/1,152 |
| Wrong destinations | 0 | 0 | 0 |

Each profile produced 4,608 files (72 × 2 generators × 2 formats × 16 scales). All PNGs reopened and all SVGs rasterized independently with librsvg. Pixel-identical images share decoder outcomes, so counts refer to verified file-reader combinations, not independent observations. Legacy misses at scales 3–16 involved IDs 18 and 26. Relative to legacy, resilient retained 60 grid sizes, grew 11 by one version and one by two. Both strict profiles chose the same sizes.

## Paired stress results

Each column includes 3,456 exposures per row. The scaled and fixed regimes each contribute 1,728. No wrong destination was returned. The generators agreed on grids, so the two columns primarily show decoder sensitivity.

| Profile | Python → jsQR scaled + fixed | Total | JS → ZXing scaled + fixed | Total |
|---|---:|---:|---:|---:|
| Legacy fast | 1,561 + 1,560 | 3,121 | 1,700 + 1,669 | 3,369 |
| Strict fast | 1,601 + 1,582 | 3,183 | 1,718 + 1,684 | 3,402 |
| Strict resilient | 1,588 + 1,579 | 3,167 | 1,719 + 1,690 | 3,409 |

| Resilient compared with | Failures before → after | Relative reduction (95% interval) | Success gain in points (95% interval) | Designs better / worse / tied |
|---|---:|---:|---:|---:|
| Legacy, jsQR | 335 → 289 | 13.73% [4.49, 21.93] | +1.33 [0.41, 2.29] | 28 / 15 / 29 |
| Legacy, ZXing | 87 → 47 | 45.98% [15.79, 65.25] | +1.16 [0.29, 2.23] | 17 / 4 / 51 |
| Strict fast, jsQR | 273 → 289 | −5.86% [−13.77, 1.85] | −0.46 [−1.07, 0.15] | 10 / 17 / 45 |
| Strict fast, ZXing | 54 → 47 | 12.96% [−5.09, 28.00] | +0.20 [−0.06, 0.52] | 6 / 3 / 63 |

The 10% legacy-relative target was met by both point estimates. The jsQR interval includes gains below 10%. Both strict-fast comparison intervals include zero. These are paired percentile intervals with 10,000 draws of the 12 complete label clusters (seed 432). Designs share template families and exposures share grids. No camera success rate can be inferred.

The two strict profiles chose different masks on 47/72 designs. Ranking increased the modeled weakest-block reserve on 32 and tied on 40, with total damaged codewords falling from 1,525 to 1,449. Those structural improvements do not imply better scanning on every reader.

## Supplemental ZBar result

ZBar in QR-only mode recovered 70/72 default PNGs per generator per profile with zero mismatches. Both failures were TEST on lines backgrounds, ID 32 (black, attendance link) and 35 (orange, long form). Strict fast and resilient chose identical grids on each. In a post hoc diagnostic, ZBar missed those two imprinted grids at every scale 1–16. Both matched plain controls decoded at scales 2–16. All 72 plain controls with resilient's version, correction and mask decoded at 16.

These two imprints changed nine and seventeen alignment-pattern modules respectively. In total 27 designs affected alignment modules, so overlap alone does not explain the misses. Keep the lettering intact. Use new fixtures to investigate detection, correction headroom and alternative grid sizes, and check with cameras. Do not relabel the reserved set as fresh validation after revising the algorithm.

## Recommendation

Use one automatic Studio path. Retain both API profiles during compatibility and hardware tests, with resilient as the provisional default for its correction reserve. Avoid claims of guaranteed superiority. Decide on a single public selection policy before release. Preserve the ability to reopen existing designs if removing the profile option.

## Reproduce or inspect

Run python experiments/validation/report.py to analyze the committed CSV only (NumPy). [outcomes.csv](outcomes.csv) contains the frozen results, [zbar.csv](zbar.csv) the supplementary check and [controls.csv](controls.csv) the follow-up. Clean strings run from 1 to 16. Stress strings concatenate the three 16-condition batches in [plan order](../performance/validation-plan.md). 1 means exact, 0 unreadable, X different, R refused. Columns with Mismatch list pixel differences by scale. Generation timings were logged under concurrent load. Use the [separate benchmark](../performance/README.md) for timing comparisons.

For a computational replay only, use a fresh checkout of this report with production sources at the tested commit, Node 24, Python 3.12, the [sweep dependencies](../resilience/README.md), Linux librsvg, GdkPixbuf, ZBar and pyzbar 0.1.9. Start with an empty build/hold directory. The generation scripts reuse completed metadata for restart. Replaying overwrites the CSVs and does not create a new holdout.

```sh
export PYTHONPATH=python/src
npm ci && npm run build
mkdir -p build/perf build/hold
git worktree add --detach build/perf/old 5a571f855edd014c5863effd8d14a04d57e4ceae
(cd build/perf/old && npm ci && npm run build)
node_modules/.bin/esbuild build/perf/old/javascript/src/index.ts --bundle --minify --format=esm --outfile=build/hold/legacy.mjs
python experiments/validation/generate.py legacy
python experiments/validation/generate.py strict
for shard in 0 1 2; do node experiments/validation/generate.mjs "$shard"; done
python experiments/validation/audit.py
python experiments/validation/report.py
python experiments/validation/third.py
python experiments/validation/controls.py
```
