# Phase 4I.5 · Independent confirmation

**Lettering has a measurable scan cost.** The primary comparison favors ImprintQR on this input mix because of international-text handling. Removing lettering from the same symbol improved clean accuracy by 0.62 percentage points and small-image accuracy by 7.54 points. Long links deserve particular attention before publication.

[Plan and frozen runner](https://github.com/cmkrause/ImprintQR/commit/bf6f980b7f4a3d201970eed44c38f401e8eaed41) · [Scans](https://github.com/cmkrause/ImprintQR/actions/runs/52396987778) · [Analysis](https://github.com/cmkrause/ImprintQR/actions/runs/52402693553) · [Intervals](contrasts.csv) · [Paired tests](paired.csv) · [Reader counts](counts.csv) · [Clean platform misses](misses.csv)

All 1,000 unique requests generated successfully. No replacements. The reserved seed 492711 has now been used. These are synthetic static images. Physical camera reliability remains unmeasured.

## Twelve-reader panel

I = Python selection 0.7 with lettering. N = ordinary Python qrcode defaults. M = I with the underlying unmodified modules restored, preserving version, correction, encoding and mask. Exact means the original text was returned without normalization.

| Condition and comparison | I | Plain | I minus plain, percentage points (95% CI) | Two-sided p |
|---|---:|---:|---:|---:|
| Clean vs N, primary | 97.78% | 96.40% | +1.38 (+0.86 to +1.89) | 1.59e−7 |
| Clean vs M | 97.78% | 98.39% | −0.62 (−0.90 to −0.33) | 2.17e−5 |
| 144 px stress vs N | 82.05% | 88.25% | −6.20 (−6.83 to −5.57) | 8.28e−71 |
| 144 px stress vs M | 82.05% | 89.59% | −7.54 (−7.95 to −7.14) | 2.45e−185 |

The primary lower limit exceeded both zero and the prespecified −1 point tolerance. The matched clean comparison also falls within that tolerance, yet the difference favors M. The tolerance is a research choice, not a guarantee. The intervals average the 12 configurations within each payload before paired t inference. The stress outcome also averages the four paired 144-pixel transformations. There are 180,000 panel checks and 1,000 statistical units.

- Among 187 international strings, clean accuracy was 98.66% for I and 87.08% for N. All 262 clean nonmatches for N involved this family (187 nuintun, 75 ZBar). Among the remaining 813 ASCII payloads, I reached 97.57% vs 98.54% for N (difference −0.97 points, 95% CI −1.43 to −0.52).
- All 12 readers agreed on the exact clean payload for 792 I, 694 N and 841 M symbols. I vs M had 53 gains and 102 losses (exact paired p = .000102). These are stricter than mean reader success. Four readers, including both generator validators, read all clean I images.
- No I output produced a panel nonmatch, including stress. Stress nonmatches on N comprised 300 ZBar, 748 nuintun and 171 legacy qrcode-reader results. M had 262 legacy reader nonmatches. A nonmatch may indicate encoding or multiplicity and need not mean a wrong destination. The [reader investigation](../alignment/) discusses known issues.

## Mobile SDK checks

Exact reads per 1,000. Google ML Kit 17.3.0 on an API 35 emulator and Apple Vision revision 4 on macOS 15.8.3. Clean rasters are four pixels per module. Blur uses radius 0.83 pixels and matched fractional offsets at each width including border.

| Reader | Image | I | N | M | Exact McNemar p vs N |
|---|---|---:|---:|---:|---:|
| Google | Upright | 989 | 1,000 | 1,000 | .000977 |
| Google | 180° | 988 | 1,000 | 1,000 | .000488 |
| Google | 144 px blur | 899 | 975 | 980 | 3.21e−16 |
| Google | 192 px blur | 992 | 997 | 995 | .227 |
| Apple | Upright | 1,000 | 1,000 | 1,000 | 1 |
| Apple | 180° | 1,000 | 1,000 | 1,000 | 1 |
| Apple | 144 px blur | 986 | 985 | 994 | 1 |
| Apple | 192 px blur | 999 | 1,000 | 999 | 1 |

No incorrect strings in 24,000 SDK checks. Zero discordances are reported as p = 1. All secondary tests are exploratory without multiplicity adjustment. Disagreement between readers matters even when a panel average looks good.

### Which imprints failed?

Every Google clean upright miss occurred among long URLs (11/207 vs 0/793 other, two-sided Fisher p = 2.41e−8). These 11 ranged from 117 to 193 bytes and spanned versions 7, 8 and 9 (5, 5 and 1 respectively). At 180° there were ten long, one short and one attendance miss. Seven long links failed at both angles. Across both angles 16 distinct designs missed at least once. The association cannot isolate URL length from density, version or other design characteristics.

| Google long-link group | Cases | Upright misses | 180° misses | 144 px misses | 192 px misses |
|---|---:|---:|---:|---:|---:|
| Block | 60 | 0 | 2 | 30 | 0 |
| Lines | 69 | 6 | 4 | 31 | 4 |
| Outline | 78 | 5 | 4 | 38 | 4 |

Different payloads received different backgrounds. This comparison cannot establish that switching to Block fixes a particular code. On long links, moving from 144 to 192 pixels raised exact Google reads from 108 to 199 of 207. Attendance links reached 199/199 upright, 198/199 at 180°, 197/199 at 144 pixels and 199/199 at 192 pixels. These measurements do not define a universal minimum print or display size.

## Reproduction

Run `python experiments/confirmation/report.py` with Python 3.12, NumPy 2.3.5 and SciPy 1.17.0 on the saved [panel](panel.csv), [Google](mlkit.csv) and [Apple](vision.csv) files. The [4H reader order](../paired/#reproduce) and five blocks apply. SDK arm strings use upright, 180°, 144 and 192 in order. 1 means exact, 0 missed, X nonmatch, E caught error and a dash unavailable.

For fresh measurements use the [confirmation workflow](../../.github/workflows/confirmation.yml) at the frozen commit. Each of four shards covers every fourth ID. One Apple batch was retried on the same image artifact after queue cancellation. Merge PANELROW by integer ID using the panel header. Split SDKROW strings into I, N and M blocks of four, also sorted by ID. The CSVs include every attempted payload. New measurements on this seed are replications, not new independent validation.
