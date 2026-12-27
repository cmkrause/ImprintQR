# Phase 3E.4c.2 · Strict clean validation and bounded recovery

**All 216 development designs produced verified PNGs.** With a one-codeword minimum in every block, both readers recovered the exact destination at every integer scale from 1 to 16 pixels per module (6,912 design-scale-reader checks). This includes tiny outputs as diagnostics only. Never assume a smaller scale is safe because a larger one passed, or vice versa.

## Method

Start at the original first passing version and correction level. Rank all eight masks by weakest remaining block margin, then fewest damaged codewords, then lowest mask number. Require the chosen minimum in every block. Try another mask after a failed check. If needed, grow up to three versions, bounded by 40, trying H down to the original correction level at each larger version. Do not lower correction or modify an imprint. Check each required lettering and background pixel in the reconstructed grid. Keep the four-module border and module size fixed. A version adds four modules per side. At a fixed physical footprint, growth could shrink lettering, so prohibit automatic growth there.

Serialize through Python QRResult.to_png and reopen the actual PNG with Pillow. Both ZXing-C++ and jsQR must recover the exact text at 3, 4, 5, 6, 8, 10, 12 and 16 pixels per module. Audit 7, 9, 11, 13, 14 and 15 only after selection. Also record 1 and 2 separately. A requested export still needs its own exact check. Mask selection is independent of the audit and tiny sizes.

| Minimum spare codewords per block | Same size | +1 version | +2 | +3 | Rejected with growth disabled | Passed both readers at all 16 scales |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 213 | 3 | 0 | 0 | 3 | 214 |
| 1 | 184 | 30 | 2 | 0 | 32 | 216 |
| 2 | 151 | 52 | 12 | 1 | 65 | 216 |

All three policies passed every scale from 2 through 16. Two reserve-zero designs failed at 1. The Python prototype raises GenerationError if no eligible candidate fits. The JavaScript policy replay checks bounded errors against the same measurements. Neither changes production. Single-reader replays picked the same winners here, but that does not establish reader equivalence. For example, case 78's highest ranked mask had positive reserve and passed jsQR at 4 yet failed ZXing there. The multi-scale checks discarded it. The original three failures (109, 127, 157) recovered one version higher under all policies.

The run recorded 307 candidate grids including diagnostic rejections and 282 distinct selected grids across the three policies. All 282 passed all six additional sizes on both readers. No holdout inputs, camera scans, SVGs or independent JavaScript PNG exports were used.

## Stress tradeoff

Repeat the [previous three seeds](repeats.md) for 65 designs whose choice differs from the prior B baseline under any policy. Reuse the identical previous B grids' results for the rest. Each decoder has 10,368 readings per policy. Larger grids change the sampled geometry. This measures the whole policy, including size and possible higher correction, rather than isolating a reserve effect.

| Reserve | jsQR scaled / fixed | jsQR total | ZXing scaled / fixed | ZXing total |
|---|---:|---:|---:|---:|
| 0 | 4749 / 4688 | 9437 | 5158 / 5065 | 10223 |
| 1 | 4834 / 4713 | 9547 | 5172 / 5067 | 10239 |
| 2 | 4862 / 4699 | 9561 | 5176 / 5077 | 10253 |

Recommend one spare word as a provisional default. Both directions beat the 10% relative failure reduction target versus fast (1,052 to 821 jsQR failures and 273 to 129 ZXing failures). Two adds 33 enlarged designs for 14 additional successes per reader overall and loses 14 fixed-size jsQR reads versus one. No wrong payloads were observed in these stress comparisons. Do not treat these as real-world probabilities.

## Reproduction

Use the [development environment](README.md) from the repository root. Outputs use 1 for exact, 0 for unreadable and X for mismatch. strict.csv lists ranked attempts in selection-scale order with 1 and 2 prepended. strict-audit.csv uses the six audit scales in ascending order. strict-stress.csv uses the previous 16-stress order. Run the two reports and JS replay without generation flags for cached results.

```sh
export PYTHONPATH=python/src
python experiments/resilience/strict.py
python experiments/resilience/strict_report.py --audit
node experiments/resilience/strict_policy.mjs
python experiments/resilience/strict_stress.py
python experiments/resilience/strict_summary.py
```
