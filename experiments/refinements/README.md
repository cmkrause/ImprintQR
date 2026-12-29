# 4I.6 · What should change after selection 0.7?

Keep the default grid. Prototype sizing advice first and an explicit retry second. This is an exploratory replay of existing images. No new scans, release, physical measurements or change to either library. The confirmation data have now informed design choices and cannot independently validate them.

## 1. Make the available space visible

The [independent comparison](../confirmation/) showed why the comparator matters. The ordinary generator's international-text results inflated the apparent clean advantage. Removing the imprint from the identical underlying grid instead improved clean panel reads by 0.62 percentage points and 144 px stress reads by 7.54. Keep UTF-8 ECI and use matched grids for evaluating the cost of lettering.

[Recomputed Google misses](size.csv) among 1,000 imprinted symbols. Clean counts include a miss at either 0° or 180° once per design. Both blurred widths include the border.

| Version | Designs | Clean misses | 144 px | 192 px | Recovered / newly missed | Test width at 4 px per module |
|---|---:|---:|---:|---:|---:|---:|
| 3–6 | 698 | 1 | 0 | 0 | 0 / 0 | 148–196 |
| 7 | 145 | 7 | 9 | 4 | 5 / 0 | 212 |
| 8 | 99 | 6 | 45 | 3 | 43 / 1 | 228 |
| 9 | 41 | 2 | 31 | 1 | 30 / 0 | 244 |
| 10 | 17 | 0 | 16 | 0 | 16 / 0 | 260 |

Google recovered 94 and lost one. Apple recovered 14 and lost one. Seven of Google's eight misses at 192 also missed a clean orientation. The 192 px miss newly introduced by enlargement was ID 507. At 144 px the identical plain grids missed 20 times on Google and six on Apple. The imprint and the sampling conditions both matter. Different versions have different contents and correction levels, so the rows do not estimate a causal effect of version. No extrapolated rates for versions 11–40.

Proposed helper for both libraries and Studio, independent of selection version

- Report total modules across including the actual border, available width divided by that total, and a test target of four times the total. Use the smaller side for constrained layouts. Expose export and intended presentation separately. Unknown camera sampling stays unknown. Never infer inches, CSS size or distance from export pixels.
- Give a prominent sizing hint below three pixels per module and a quieter suggestion from three to below four. At four or more keep the real-device test reminder. No badge claiming success, export block or silent resizing. On a classroom slide enlarge the placed code, preserve its border and test from the back row. Offer shortening the link only if the author controls the destination.
- Example for version 8 with the default border at 144 px — “2.53 pixels per module. Try 228 px across including the white border. Test at the intended distance.” With a six-module border the target becomes 244 px. The helper in [audit.py](audit.py) checks custom borders and endpoint versions.

At 144 px the under-three hint would flag 472 designs including all 101 Google misses and 371 successes. Under 2.5 would flag only 58 and miss 54 failures. Under four would flag everyone. At 192 px only version 10 falls below three and **all eight Google misses were above three**. These bands communicate sampling conditions, not predictions. In the [density sweep](../density/) stronger blur reduced Google reads to 2/100 at three versus 97/100 at four. Registration mattered and even five sometimes failed. Treat four as an experimental target pending field checks.

Keep the weakest-block reserve and damaged words as technical diagnostics. Flagging one nominal spare word would select 233 designs but catch only 17/101 blurred and 4/16 clean Google misses. The archive lacks the minimum across cutoffs for these 1,000 designs. Do not turn reserve into a scan probability or loosen the three-cutoff gate. The [0.7 parity replay](../mobile/) supports keeping that gate.

## 2. Offer a retry after a failed test

[Replay](retry.csv) of [150 long and 50 attendance links](../mask-blur/) using only masks already eligible under both validators and preserving at least the current nominal reserve. Sort by reserve descending, damaged words ascending and mask ascending. The first entry reproduces the original in all 200 cases. Try the next two in order, stopping on an exact read in the same condition. Count unavailable alternatives as no recovery.

| Long links | Original misses | First extra recovers | Up to two recover | First replacement loses prior passes | Larger original recovers |
|---|---:|---:|---:|---:|---:|
| Google clean | 3 | 2 | 2 | 2 | — |
| Google 144 px blur | 66 | 13 | 21 | 20 | 64 |
| Apple 144 px blur | 11 | 6 | 7 | 6 | 11 |

Only 107/150 long links had one eligible alternative and 83 had two. Of the 66 Google blur misses, 46 had an alternative. No attendance miss could be rescued in this sample and swapping lost one Google blur pass. These are conditional opportunities requiring feedback from the failing reader. A success on one reader may fail elsewhere. The 192 px column and retries overlap and cannot be added.

[Hard cases](targeted.csv) use the separate [ten known misses and ten controls](../alternatives/). The original eligibility standard here used the Python validator and a positive reserve at each cutoff. With the additional nominal reserve floor, two retries recovered 9/10 upright and 6/10 on a single candidate passing both SDKs across four orientations and two blur conditions. Searching every reserve-preserving mask improved neither count. Dropping that additional floor recovered 10/10 upright and 7/10 across conditions with two retries. Keep the floor for the prototype. These selected cases cannot estimate a general success rate.

Proposed interaction — “Try another pattern” after testing at adequate size. Keep the original selectable. Generate at most two alternatives on demand at identical version, correction, encoding, lettering, position, colors and border. Retain all 0.7 checks and the nominal reserve floor. Revalidate at export size. Explain when none qualify. Require explicit selection and preserve the exact chosen grid on reopen before offering this in Studio. Test saved-design compatibility separately. No automatic switch based on a generic decoder.

## 3. Limit further selection research

- [Alignment controls](../alignment/) recovered 8/10 native Google misses by restoring the center, sometimes cutting letters. Test protecting only alignment cells that can be restored without changing ink or the requested background. If that yields no visual degrees of freedom, stop. Keep destructive restoration strictly diagnostic. Avoid automatic shifts, color changes and version increases.
- [Twenty structural rules](../ranking/) and the [fresh learned comparison](../prediction/) traded wins for losses. Keep the current tie-break. A broader mask search with hindsight still fell short of enlarging the image. Skip more weight tuning.
- [Matched pairs](pairs.csv) freeze the 16 confirmation misses with 16 different clean successes. Process misses by ID, require identical version and correction, then prefer family, label, style, colors, nearest byte length and lowest ID in order. All match family, 15 match label and 15 style. Six misses use 2027. Include that label as a regression example without hardcoding it. SDK strings follow confirmation order. Recreate from confirmation/generate.py with the listed IDs.
- When physical tests resume, randomize these pairs separately from an unselected sample. Compare original and plain at matched widths and two orientations on screens and paper. Record device, distance, module size, exact first read, time and any wrong destination. For failures retest the original alongside enlargement and retries to distinguish ordinary repeat success. Record failures to generate or find alternatives. No physical result is implied here.
- Before advancing selection to 0.8, freeze one candidate rule and evaluate on fresh independent payloads. Require a reproducible paired benefit, report new clean losses separately by SDK and orientation, check wrong reads, Python/JS agreement, runtime and unchanged artwork. Keep payloads together across transformations. Sizing metadata alone can ship under library version changes while selection stays 0.7.

## Reproduction

Run `python experiments/refinements/audit.py` from the repository root with Python 3.10+ and the committed archives. No external dependencies. In size.csv I is imprinted and M is matched plain. Subgroups overlap and pitch groups refer to 144 px. In retry.csv available_k counts designs with at least k extras. First-swap losses always refer to a forced first swap. Larger recovery applies only to blur. In targeted.csv each success includes the original and up to max_extra eligible masks. The original policy uses the earlier eligibility rules and preserve adds the reserve floor.
