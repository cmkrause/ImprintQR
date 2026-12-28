# Can a different mask or version rescue persistent misses?

[Plan](PLAN.md) · [Platform run](https://github.com/cmkrause/ImprintQR/actions/runs/52384464245) · [Earlier alignment study](../alignment/)

**Keep selection 0.7 while investigating how to rank masks.** Every previously missed design had an eligible mask at the same version that both platforms read upright. Nine had one that passed every condition. Neither neighboring version rescued the remaining design. No lettering was removed or moved.

Google ML Kit 17.3.0 (Android API 35 emulator) returned 2,240 exact reads and 176 misses. Apple Vision revision 4 (macOS 15.8.3) returned 2,394 exact reads and 22 misses. Neither returned a wrong string. These totals include deliberately ineligible candidates. The Apple job used the original image artifact on retry after a queue cancellation.

| Selection | Previous misses passing upright | Previous misses passing all | Controls passing all |
|---|---:|---:|---:|
| Current | 0/10 | 0/10 | 9/10 |
| Next eligible mask | 9/10 | 6/10 | 8/10 |
| Lowest visual penalty | 8/10 | 6/10 | 7/10 |
| First eligible one version higher | 9/9 | 6/9 | 9/10 |
| First eligible one version lower | 3/3 | 2/3 | 3/3 |
| Any single passing mask at current version, chosen after scanning | 10/10 | 9/10 | 10/10 |

All rules preserved upright scans on all applicable controls. The runner-up introduced a rotation failure for 3023. Penalty selection also lost 3019 under blur. The last row measures what was possible with hindsight. It does not predict a deployable selector's results.

- **877v7** had only four eligible masks. Two worked upright, all failed at 180° on Google. Version 6 lacked capacity and every version 8 mask had zero correction reserve. Six version 8 masks passed all Google checks despite that shortfall. We excluded them.
- **1318v8** had six higher-version masks that passed at matched sampling. Only five also passed at the original width. The same-width check matters even when the design-level result is unchanged.
- **3007v8** had a passing alternative at its original version. None of its eight higher-version masks passed every orientation on both platforms.

Next compare inexpensive ranking features on a broader development sample with payloads kept together across versions. Require gains on previously difficult cases without sacrificing successful controls or legibility. Leave seed 492711 untouched until a rule is frozen. Actual device and paper tests remain outstanding.

## 4I.4d.3–4 · Design and limits

[trial.py](trial.py) pairs each of the ten previous clean Google misses with an unused successful control of the same version, matching the correction level in all ten pairs. The sample deliberately overrepresents difficult codes. These are repeated, exploratory comparisons on known cases. No population significance or real-camera success rate can be inferred.

We kept the same text pixels, colors, background, centering, payload and correction level within each design. Each available version used all eight masks. Twenty designs fit at their original and next higher version, six also fit one version lower. The six were short payloads previously constrained to version 8. Adjacent versions relax that constraint for diagnosis only. At a fixed width, a higher version shrinks every module and the physical lettering.

[Eligibility](eligibility.csv) requires positive remaining correction capacity in the worst block at luminance thresholds 96, 128 and 160, plus the generator's exact clean decode checks at 3, 4, 5, 6, 8, 10, 12 and 16 pixels per module. Of 368 candidates, 349 qualified. Unqualified masks are retained in the raw scans only.

[Google](mlkit.csv) and [Apple](vision.csv) each received 2,416 PNGs. [Candidate strings](candidates.csv) encode exact (1), missed (0) or wrong (X) reads for four clean rotations (0°, 90°, 180°, 270° at four pixels per module), moderate blur (three pixels per module, radius 0.83) and strong blur (four, radius 1.20). Adjacent versions add strong blur at the original image width. At the original version this duplicates the sixth check. All blurred arms reuse the prior fractional offsets. A pass requires both SDKs on the same candidate.

[Options](options.csv) counts qualifying masks per design and version offset. Native means upright, rotated includes all four orientations, matched adds both blurs and all adds the fixed-width check. [Rules](rules.csv) compares production selection with the next eligible mask by reserve, changed codeword count and mask number (falling back to the original), minimum qrcode.util.lost_point on the thresholded final matrix, and first eligible by production ranking at each neighboring version. These exploratory rules use no SDK outcomes at selection time. The best observed mask per design requires knowing outcomes in advance.

### Generation cost

[Timing](timing.csv) in [bench.py](bench.py) used one warm-up and three measured passes per input in shuffled order, Python only. Median wall times across 60 measurements per mode were 51.7 ms for production generation, 143.0 ms for exhaustive clean screening at the current version and correction level, and 320.2 ms including both neighbors. The experimental loops include extra reserve calculations and skip the production version search. These are local implementation costs, excluding mobile SDK scans. They do not predict browser latency.

## 4I.4d.5 · Reader scope

[formats.py](formats.py) compared single and multiple reads with QRCode and QRCodeModel2 on ZXing-C++ 3.0.0, 3.1.0, 3.1.1, 3.2.0, 3.2.0.post1, 3.2.1, 3.2.2 and 3.2.3. All eight produced identical [per-image statuses](formats.csv), stored once after checking equality. Each API and filter returned 2,410 exact and six misses on the 2,416 trial images. All six misses came from the already ineligible 3115v8 mask 2.

On the four [known false detections](../alignment/micro.csv), both APIs changed from wrong to missed with Model 2 filtering. On an additional mixed image the broad multiple-reader detected both a standard symbol and a real Micro QR (M). Narrowing that check reported only the expected standard code. Consider Model 2 for generated symbols only. Preserve multiple-code rejection on editable image import. No validator has been changed. For the separate qrcode-reader 1.0.4 correction defect see the [isolated reproduction and full replay](../alignment/#legacy-javascript-reader). Keep the unmodified reader visible in historical results.

## Reproduction

Use the [prior environment](../alignment/#reproduction) and generator revision in the workflow. From the repository root, run the following with Python 3.12 and the pinned Python dependencies installed. Node is unnecessary for these trials.

```sh
export OPENBLAS_NUM_THREADS=1
d=experiments/alternatives
python "$d/summarize.py"  # rebuild tables from saved observations
python "$d/bench.py"      # optional, replaces local timings and eligibility
bash "$d/replay.sh"       # optional, installs isolated wheels in temporary folders
```

For fresh SDK observations run [Mobile QR stress and diagnostics](../../.github/workflows/mobile.yml) in alternatives mode and extract both SDK CSVs into this directory before rerunning summarize.py. Keep the prior alignment and density data in place.
