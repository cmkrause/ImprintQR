# Phase 3E.4c.1 · Separate clean acceptance from stress ranking

**Prioritize a clean export gate before speed work.** Of 216 development designs, 213 Candidate B grids passed both readers at every tested clean scale from 3 through 16 (3, 4, 5, 6, 8, 10, 12, 16 pixels per module). Three failed at multiple scales. The same three failed at the default 16 in jsQR under current resilient and B. The earlier clean checks used jsQR at 4 and ZXing at 16, missing these failures. The test grid is rendered losslessly in memory, not a round-trip through every export format.

| B clean reads of 216 | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 12 | 16 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| jsQR | 212 | 216 | 216 | 216 | 216 | 216 | 213 | 216 | 215 | 213 |
| ZXing-C++ | 213 | 213 | 213 | 216 | 216 | 216 | 216 | 216 | 216 | 216 |

All 216 B grids passed both readers under all three mild tests (1,296 exact reads). A successful mild distortion can coexist with a clean failure. Pixel scale and resampling affect the decoder. Plain controls passed every clean scale except two jsQR misses at 1. Never infer a universal minimum safe size from this sample.

## Reproducible exceptions and recovery

- Cases 109 (GEOG001), 127 (ACCESS) and 157 (QUIZ / 02) were the only B selections with a negative weakest margin. Each had one original viable mask. The structural model is a useful warning, not a guarantee.
- A diagnostic retry one version higher at H (5→6, 5→6, 4→5 respectively, the last also increasing correction from Q) passed all eight masks on both readers at all eight tested clean scales from 3 to 16. The overall side grew four modules. Keep pixels per module fixed to retain text size. A fixed-size layout would need explicit handling. These retries are excluded from the rankings.
- JS fast case 78 passed jsQR at 4 but failed it at 6 and failed ZXing at all four primary scales. B passed both at all four. Fast also had six negative-margin selections that failed jsQR at 8 and 16.
- Across 802 unique grid/control rows, one stressed nonmatch occurred on the current Python mask for 167, the second seed at fixed size with ink loss. ZXing reported ITF 9671. Restricting detection to QR yielded no read. Keep nonmatches as failures. No B read yielded a different payload.

## Fresh stresses

Three new paired seeds per design using the [same 16 stresses](README.md), 10,368 attempts per column per rule. Repeated exposures do not add independent designs. Payload checks require exact text.

| Rule | Python → jsQR | JS → ZXing |
|---|---:|---:|
| Fast | 9316 | 10095 |
| Current resilient | 9360 | 10152 |
| Codewords | 9410 | 10178 |
| A | 9412 | 10181 |
| B | 9413 | 10181 |
| Plain at B level and mask | 9724 | 10328 |

B reduced failures versus fast by 9.22% and 31.50%. Scaled/fixed gains were +68/+29 and +45/+41. Descriptive paired 95% intervals for percentage-point gains were 0.54–1.32 and 0.27–1.65 (10,000 draws of 36 label clusters). Case 78 contributed 36 of the 86 JS gains. The 10% goal remains unmet in Python. Of 955 jsQR and 187 ZXing B misses, 638 and 40 respectively were also missed on the identical exposure without lettering. The imprint adds risk, and some conditions defeat plain codes too. No design failed every stress. These are artificial tests, not field probabilities.

Of the original 20 Python losses, six remained losses across the new runs combined (28, 29, 67, 113, 141, 165), four tied and ten improved. Long payloads 29 and 113 lost five and six reads. Of five original JS losses, four improved and one tied. Across the 15 A/B disagreements, B won/lost/tied 4/5/6 and 1/1/13 respectively. Seed deltas B minus A were −1/+5/−3 and 0/+1/−1. Keep both as controls. No compelling winner emerged.

## Visual review and next decision

Reviewed paired center crops for all 72 outline designs (Python fast vs B). No systematic change in letter clarity was apparent. Black lettering can blend into the surrounding pattern (e.g. PAY 59 and GO / arrow 168). This is a qualitative screen, not a human legibility study. Preserve all imprint pixels, color, spacing and physical letter size.

Prototype rejection of negative margins plus exact output-size and multi-scale checks. Try alternate masks, then a larger grid only where size constraints permit. Fail explicitly if none qualify. Benchmark independent implementations and the cost of a second reader before choosing runtime dependencies. Retain case 78 and the three clean failures as regression fixtures. Require clean exact reads for supported exports, separately report stress performance and validate physical devices before making claims.

## Replay

Use the [sweep environment](README.md) from the repository root. Only development inputs are used. The 72 reserved designs remain untouched. Run check_repeats.py alone with cached data for summary statistics.

```sh
export PYTHONPATH=python/src
python experiments/resilience/repeat.py
python experiments/resilience/sizes.py
python experiments/resilience/check_repeats.py
python experiments/resilience/recovery.py
python experiments/resilience/check167.py
python experiments/resilience/inspect_pairs.py
```

In repeat.csv mask −1 removes the imprint from B. Basic fields contain clean scales 4/6/8/16 then three 6-pixel tests (3° rotation, 0.65 blur, and reducing total side by seven pixels followed by −2° rotation and 0.45 blur). Remaining fields follow the original order with seeds 22200, 32200 and 42200 plus design ID. sizes.csv uses 1/2/3/5/10/12. Codes 1, 0 and X denote exact, unreadable and different payload.
