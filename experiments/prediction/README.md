# Can a learned rule improve mask selection?

[Plan](PLAN.md) · [Frozen code and SDK run](https://github.com/cmkrause/ImprintQR/actions/runs/52393486245) · [Choices and paired reads](paired.csv) · [Summary](summary.csv)

**Keep selection 0.7.** The model recovered six Google reads and lost seven on the primary 144-pixel endpoint (exact paired p = 1). It introduced new clean misses on two different payloads. Neither SDK returned an incorrect string across 2,432 image checks.

## 4I.4d.9 · Model selection

Use the [mask archive](../mask-blur/) with the four targeted diagnostics excluded. The 300 development payloads comprise 250 long URLs and 50 attendance links. All masks for a payload stay together in each of five shuffled folds. The original seed family supplies both development and fresh challenges using different indices. The generator checks that all 540 payloads are distinct.

Each training example compares two eligible masks for the same payload. Predict which mask has higher utility, scoring an exact clean read as five points and an exact 144-pixel blur read as one point on each SDK. Discard utility ties, include both orders, and give each informative payload equal total weight. Features are differences in nominal and worst-threshold reserve, damaged word count, normalized visual penalty and edge count, simulated smoothing deficit and one-hot mask identity. The classifier never sees the URL or scanner results as inputs at prediction time.

Compare each alternative with the production choice, average forward and reversed preferences, and require at least 0.60 preference to switch. This score is not an estimated probability that a scan will succeed. Minimize new clean losses, then maximize net blur gains and clean gains. Counts below are paired gains / losses over the 300 held-out predictions. No Apple clean read changed.

| Model | Changed | Google clean | Google blur | Apple blur |
|---|---:|---:|---:|---:|
| Logistic regression | 70 | 1 / 1 | 8 / 7 | 4 / 3 |
| Decision tree | 53 | 0 / 2 | 4 / 9 | 1 / 1 |
| Random forest | 36 | 0 / 1 | 1 / 7 | 1 / 3 |
| Gradient boosting | 48 | 1 / 1 | 4 / 8 | 1 / 2 |

Every model introduced at least one clean regression here. Logistic regression won the relative comparison and was refitted on all 300 cases for the planned independent development challenge.

## 4I.4d.10 · Fresh paired challenge

Use the first 180 long links and 60 attendance links starting at index 6000 of the [existing generator](../paired/run.py). For each payload hold text, version, error correction, styling, alignment and raster registration fixed. The [eligibility screen](../mask-blur/score.py) checks reserve at three brightness thresholds, retains at least the current nominal reserve and requires exact jsQR and ZXing-C++ reads at eight scales. The workflow uses the original pinned generator so selection 0.7 is evaluated on the archive's terms. The newer Python Model 2 filter is outside this comparison.

68 designs had only one eligible mask. Logistic regression switched 52 long links and 12 attendance links. We scanned 304 distinct design choices at four settings, sharing a single observation on each unchanged pair. That is 1,216 images per SDK. Both clean orientations use four pixels per module. Both downsampled images use Gaussian radius 0.83 pixels. Reference and challenger share each offset.

Google ML Kit 17.3.0 on an Android API 35 emulator and Apple Vision revision 4 on macOS 15.8.3 returned the following exact reads out of 240.

| Reader | Condition | Current | Model | Gains | Losses | p |
|---|---|---:|---:|---:|---:|---:|
| Google | Clean upright | 235 | 236 | 2 | 1 | 1 |
| Google | Clean 180° | 237 | 237 | 1 | 1 | 1 |
| Google | 144 px blur | 168 | 167 | 6 | 7 | 1 |
| Google | 192 px blur | 233 | 235 | 3 | 1 | .625 |
| Apple | Clean upright | 240 | 240 | 0 | 0 | 1 |
| Apple | Clean 180° | 240 | 240 | 0 | 0 | 1 |
| Apple | 144 px blur | 231 | 232 | 1 | 0 | 1 |
| Apple | 192 px blur | 240 | 240 | 0 | 0 | 1 |

IDs 6686 and 6803 lost clean Google reads upright and at 180°, respectively. On current selection all five upright misses came from the 180 long links. All 60 attendance cases passed clean on both platforms at both angles.

A secondary comparison shows how strongly sampling matters. Keeping the original mask and moving from 144 to 192 pixels recovered 67 Google reads and lost two. Apple recovered nine and lost none. This comparison holds the blur radius fixed in pixels, so it cannot establish a universal display or print minimum.

The primary endpoint is Google at 144 pixels. Use a two-sided exact McNemar test on discordant pairs only. Other p values are descriptive. Zero discordances are reported as p = 1. The intention-to-compare denominator includes all 240 payloads. Repeated sizes, rotations and readers do not multiply the independent sample size. Few switched cases limit power, and these static simulations do not measure camera success.

## 4I.4d.11 · Implementation decision

The predeclared clean and primary blur requirements both failed. No model, dependency or new selector was added to production. Further tuning on these 240 would turn them into training data. Proceed to independent confirmation of selection 0.7 with explicit clean failure reporting and separate phone testing.

Median model selection cost across all 240 cases was 0.307 ms (95th percentile 0.387 ms) on the Python runner, including immediate returns for singletons. This excludes generation, feature extraction and candidate screening. It is not end-to-end or browser timing.

## Reproduction

Run `node experiments/prediction/report.mjs` from the repository root to regenerate summary.csv. The four positions in each paired string are upright, half-turn, 144 pixels and 192 pixels. Values 1, 0 and X mean exact, missed and incorrect. For training and fresh SDK replay run [Mobile QR stress and diagnostics](../../.github/workflows/mobile.yml) in prediction mode. The image job emits CVROW, WINNER, CHOICE and PREDICT_MS. The SDK jobs provide ordered CSV artifacts. [train.py](train.py) generates the same file order as the choice rows, original then changed candidate when applicable. SDK revisions and runtimes may vary.
