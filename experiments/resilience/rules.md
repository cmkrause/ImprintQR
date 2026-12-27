# Phase 3E.4b · Ranking with fixed artwork

**Take B into performance and portability testing, with A and plain codeword count as controls.** Keep production unchanged pending independent validation. Across 216 development designs B recovered 37 of 384 Python failures (9.64%) and 22 of 94 JavaScript failures (23.40%) versus fast. The 10% target needs 39 and 10 recoveries respectively. A and B differ on only 15 designs. There is little evidence to distinguish their general performance.

## Imprint constraint

The mask is the only variable. Every reconstructed matrix passed exact RGB assertions for all lettering and required white background pixels at their original positions (1,728 grids). All use the original level, size and overlay. Unconstrained surrounding modules can still change perceived readability, particularly with outlines. These are pixel checks, not human ratings. Reject visual regressions. Never punch holes in lettering or its background to restore QR patterns. Inspect the surrounding context before adoption.

## Protocol

Replay the [development sweep](README.md) with the [structural measurements](structure.md). Exclude masks failing the engine's clean check. Use ascending mask number to break remaining ties. A maximizes weakest margin after minimizing affected codewords. B reverses those priorities. C minimizes damaged codewords minus twice the weakest margin, then penalty. D maximizes the sorted margin vector lexicographically starting with the lowest margin, then minimizes codewords (redundant for identical vectors). E and F take the first three in A order or all if fewer. E maximizes the native six-profile weighted score then minimizes penalty. F minimizes penalty alone. These are individual choices of weights and shortlist size, not exhaustive searches.

Native scores were computed independently from the 16 evaluation stresses. The replay verified every current resilient winner against the earlier experiment. A–D and F use no simulated scans to rank. This replay precomputes all scores for comparison and does not estimate runtime.

| Rule | Python → jsQR scaled / fixed | Total | JS → ZXing scaled / fixed | Total | Same mask across engines |
|---|---:|---:|---:|---:|---:|
| Fast | 1521 / 1551 | 3072 | 1697 / 1665 | 3362 | 215 |
| Current resilient | 1519 / 1542 | 3061 | 1706 / 1664 | 3370 | 123 |
| Codewords | 1546 / 1559 | 3105 | 1710 / 1674 | 3384 | 216 |
| A | 1547 / 1558 | 3105 | 1710 / 1675 | 3385 | 216 |
| B | 1550 / 1559 | 3109 | 1710 / 1674 | 3384 | 216 |
| C | 1547 / 1558 | 3105 | 1707 / 1673 | 3380 | 216 |
| D | 1549 / 1557 | 3106 | 1707 / 1669 | 3376 | 216 |
| E | 1527 / 1546 | 3073 | 1707 / 1669 | 3376 | 155 |
| F | 1522 / 1545 | 3067 | 1706 / 1668 | 3374 | 216 |

Each stressed total is out of 3,456. All candidates passed all clean cross-checks. JS fast missed one. Cross-engine agreement here uses shared structural measurements and recorded viability, so independent TypeScript mapping still needs verification.

B beat / lost to fast on 40 / 20 designs for Python and 12 / 5 for JS. Descriptive 95% paired bootstrap intervals for percentage-point changes were +0.23 to +1.91 and +0.06 to +1.45 (10,000 draws of 36 label clusters, no selection adjustment). Case 78 contributed +2 and +11. Excluding it leaves JS at 11 fewer failures out of 83. Python gained 16 long-form reads but lost two Unicode reads. Check those regressions and add independent stress seeds before freezing a finalist. Do not tune on the reserved designs.

## Reproduce

With the [sweep dependencies](README.md) and Node 24, run from the repository root. Only the last step is needed to replay cached scores. Empty score cells denote ineligible masks.

```sh
PYTHONPATH=python/src python experiments/resilience/probes.py
python experiments/resilience/compare_rules.py
```
