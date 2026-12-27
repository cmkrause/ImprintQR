# Phase 3E.4a · Structural damage and scan outcomes

**Start Phase 3E.4b with fewest damaged codewords.** Keep the clean decode gate. Test weakest-block margin as a secondary criterion and study reserved-pattern overlap separately. These are exploratory development results. No selector shipped.

## Paired replay

Use the [existing simulation](README.md) and the same first passing level, clean-eligible masks and 16 stressed images per design. Each column has 3,456 cross-decoder trials. Break ties by lower mask number. The last columns give expected successes under uniform tie-breaking.

| Rule | Python → jsQR | JS → ZXing | Tied designs per engine | Python tie mean | JS tie mean |
|---|---:|---:|---:|---:|---:|
| Fast | 3072 | 3362 | 0 | 3072 | 3362 |
| Fewest binary module changes | 3075 | 3367 | 30 | 3077.03 | 3368.53 |
| Fewest damaged codewords | 3105 | 3384 | 70 | 3099.55 | 3379.00 |
| Highest minimum block margin | 3089 | 3379 | 136 | 3090.77 | 3377.72 |
| Highest total signed reserve | 3105 | 3384 | 70 | 3099.55 | 3379.00 |

At a fixed level, total signed reserve is a constant minus damaged codewords. Do not double weight it. The weakest margin was informative when it differed. Among viable within-design pairs differing in metric and outcome, it favored the better mask in 612/932 and 194/243 comparisons respectively. Codeword count did so in 966/1613 and 310/414. Pair counts are dependent and cover different subsets.

The codeword rule passed all 216 clean cross-checks in both directions. Gains over fast at scaled/fixed size were +25/+8 and +13/+9. It improved 39 designs and hurt 21 in Python, improved 13 and hurt 6 in JS. Resampling 36 label clusters 10,000 times gives descriptive 95% intervals of +0.12 to +1.79 and +0.06 to +1.45 percentage points. These intervals do not account for choosing among rules. JS gained 11 of its 22 reads on gray WIFI alone (case 78, mask 2). Without that design JS failures fall from 83 to 72. Short payloads account for 17 of the 22 gains. Python lost two net Unicode reads.

## What the proxy measures

Rebuild each byte-mode grid and verify its post-overlay penalty, unmasked bytes, remainder bits and reassembled parity against the encoder. Compare original modules to the production binary luminance threshold. A changed bit charges its whole eight-bit codeword once, including parity words. Deinterleave data and parity separately, allowing unequal block sizes. Each block's signed margin is half its parity length rounded down minus affected codewords. Negative means beyond the modeled correction budget. Surplus in another block cannot repair it.

Across 1,728 masks, 255 of 268 negative-margin masks failed both clean checks, yet 13 passed both. Five nonnegative masks missed at least one clean check. Thresholding colored artwork cannot reproduce adaptive scanning, so retain actual decoding. No remainder bits changed.

**Reserved patterns need separate testing.** Binary changes touched reserved modules on 952 grids across 120 designs, including alignment patterns on 656 grids and other reserved cells on 296 (including timing and format locations). Only five designs varied in reserved flip count across masks. A mask ranking alone has little leverage here. Compare current rendering with protected patterns and small imprint shifts, measuring both scan outcomes and lettering legibility. Overlap alone does not establish causation.

## Reproduce

Use the [same dependencies](README.md) and run from the repository root without Python optimization. The first command regenerates [damage.csv](damage.csv), keyed by development ID and mask. The second replays paired gains from the CSV. No holdout data is required.

```sh
PYTHONPATH=python/src python experiments/resilience/structure.py
python experiments/resilience/sensitivity.py
```
