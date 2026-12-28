# Can inexpensive visual features choose a safer mask?

[4I.4d.6–8 replay](https://github.com/cmkrause/ImprintQR/actions/runs/52392150931) · [Paired counts](summary.csv) · [Source](study.py)

**Retain selection 0.7.** None of the 20 rules avoided clean losses while consistently improving stress results. The production change is limited to Python validation. No change to the shared ranking is justified by these data.

### Why recovering eight of ten misses was misleading

Minimizing finder-like cores recovered eight of ten selected upright Google misses. On the broader 298 payloads the same rule traded one clean success for one recovery, then lost more blurred Google reads than it recovered.

| Google ML Kit, 144-pixel blur | Gains | Losses | Net |
|---|---:|---:|---:|
| Development, 100 | 4 | 15 | −11 |
| Other long links, 148 | 9 | 12 | −3 |
| Attendance, 50 | 0 | 1 | −1 |
| Total | 13 | 28 | −15 |

Apple Vision gained seven blurred reads and lost six across the same 298 cases. These outcomes measure changes from current selection, not scans of independent new payloads.

Eighteen rules lost at least one clean Google read among those 298 payloads. The two remaining rules changed only ties. Maximizing the ring count gained three blurred Google reads and lost ten. Minimizing crosses broke even on blurred Google reads (10 gains and 10 losses) and lost two blurred Apple reads without a gain. On the ten controls it also lost a Google stress pass. No statistical superiority is claimed after exploring multiple rules.

For 877v7, six rules found an upright Google success. None could solve the full rotation panel because all eligible original-version masks failed at 180°. Keep the correction reserve intact.

### Decision for 4I.5

Freeze the current selection order and the revised validation scope for independent comparison. Test exact clean output and paired stress differences separately. Include screen and print checks before extrapolating to camera behavior.

## What changed in production

Python now limits generated-symbol validation, fallback checks and export verification to ZXing-C++ QRCodeModel2. The exact destination must still match. A [regression test](../../python/tests/test_format_scope.py) checks standard and Micro symbols with identical payloads, a wrong payload and mixed artwork. Python import still checks for multiple QR symbols across the QR family. The [format experiment](../alternatives/) explains why the two paths need different scopes. The TypeScript generator uses jsQR and has no ZXing-C++ filter to change. No selection version bump or changes to lettering, correction limits or Studio.

## 4I.4d.6 · Candidate features

Threshold the final colored matrix at 128 using the existing luminance weights. Count each feature in a single pass or bounded local neighborhood. None requires another image render or decoder invocation.

| Feature | Quantity counted |
|---|---|
| cores | Overlapping 1011101 sequences along rows and columns, including real finder cores |
| ring | Dark samples at offsets 8 and n−9 on the first seven rows and columns near the finders |
| isolated | Interior cells opposite in color to all four immediate orthogonal neighbors |
| squares | Uniform 2 × 2 blocks ending at an interior cell |
| crosses | Isolated dark centers with dark cells two steps away in all four cardinal directions |

These counts are proxies. They do not identify what a reader actually detected.

## 4I.4d.7 · Comparison

For each count, minimize and maximize it separately. Prefer the current mask on equal scores, then more spare correction capacity, fewer altered words and lower mask number. Never decrease the nominal spare margin. A second exploratory pass (tie prefix) also requires the same damaged word count. That yields 20 rules. Each uses the archived eligibility gates for its own dataset.

- [Earlier masks](../mask-blur/) supply 100 development links, 148 additional long links and 50 attendance links. Clean means upright at four pixels per module. Stress means the original 144-pixel blur. The archived candidates passed both library validators.
- [Rotation trials](../alternatives/) supply ten selected misses and ten controls at the original version only. Stress here requires all four clean orientations and both blur conditions to pass for that SDK. This archive applied Python eligibility only. The two overlapping long links 1150 and 1318 and four historical diagnostics occur only in this rotation panel.
- The script asserts 318 unique payloads. All comparisons use saved outcomes for the same payload, version, correction, style and placement. No new camera scans were collected. This is exploratory reuse of known material. The selected misses are enriched for failures and cannot predict population benefits. Confirmation seed 492711 stays reserved.

In summary.csv, g and a mean Google ML Kit and Apple Vision, c and s mean clean and stress. Gains are previous misses now exact. Losses are previous exact reads now missed. Count these separately within each SDK and condition. Never sum correlated observations as independent trials.

## Reproduce

Run [Replay mask ranking](../../.github/workflows/ranking.yml) manually or install its pinned dependencies from the repository root and run `python experiments/ranking/study.py`. The script rebuilds features.csv, paired.csv and summary.csv from the committed observations. The workflow also attaches all three outputs. In paired.csv, 0 and 1 suffixes denote clean and stress, and new denotes the selected candidate.
