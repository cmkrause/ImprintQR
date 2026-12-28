# What causes persistent misses and wrong reads?

Phases 4I.4d.1 and 4I.4d.2 follow the [study plan](PLAN.md) using [4I.4c](../density/) material. Selection 0.7, Studio, released dependencies and the reserved confirmation seed remain unchanged. All comparisons require exact payload equality. In the data, 1 means exact, 0 means no usable result and X means a different string.

## Does the central alignment pattern matter?

We took all 204 designs in versions 7–10. For each, [probes.py](probes.py) isolates changes to the central 5 × 5 pattern and verifies that the other altered modules belong to the encoded stream. The four arms share the same payload, version, correction level, mask and registration.

- **Full** is the production imprint.
- **Restored** puts the original alignment pattern back into the imprint. This can cut through letters and is for diagnosis only.
- **Alone** applies only the imprint's changes inside the pattern to a plain symbol.
- **Plain** leaves the underlying matrix untouched.

Native is a clean render at four pixels per module. Moderate uses three with a 0.83 pixel Gaussian radius. Strong uses four with a 1.20 pixel radius. Both blurred conditions retain the previous fractional offsets. The conditions change sampling as well as blur. For each SDK we reused 816 prior observations for the blurred full and plain arms, checked the reconstructed controls pixel by pixel, and ran 1,723 new scans including 91 rotation and padding checks. See the [workflow run](https://github.com/cmkrause/ImprintQR/actions/runs/52381839883), [Google](mlkit.csv) and [Apple](vision.csv) outputs.

Google ML Kit 17.3.0 on an Android API 35 emulator returned 1,647 exact and 76 missed reads. Apple Vision revision 4 on macOS 15.8.3 returned 1,714 exact and nine missed reads. Neither returned an incorrect string in the new scans. These checks include artificial controls and repeated images.

### Persistent ML Kit misses

For 3057v7, 1150v8 and 1318v8 the full imprint failed and restoration succeeded in all three conditions. On clean images, changing only the central marker also caused all three to fail. For 877v7 the restored image still failed and the marker-only image passed in all three conditions. Changes outside the marker are sufficient to reproduce that miss. This experiment cannot identify which internal detection step failed.

Across all 204 native designs, ML Kit read every plain symbol and missed ten full imprints. Restoration recovered eight. In the 20 matched short payloads it read 17/20 full version 8 symbols and 20/20 at each other version. Restoration recovered 3002 and 3083 but left 3092 unreadable. All three passed with marker-only changes, suggesting an interaction with the rest of the imprint. All 48 native version 8 long links passed with either SDK. Version alone is a poor exclusion rule.

Of 13 [orientation probes](orientation.csv), nine initially failed in ML Kit. Every one passed after at least one quarter-turn rotation (90°, 180° or 270°), but no single angle rescued all nine. Two originally successful designs failed at some angle. Adding one to four white pixels on every side helped four of nine at some padding width. Vision passed every orientation and padding check.

### Long links, exact reads out of 94

| SDK | Condition | Full | Restored | Alone | Plain | Gains / losses | p |
|---|---|---:|---:|---:|---:|---:|---:|
| ML Kit | Native | 93 | 94 | 91 | 94 | 1 / 0 | 1 |
| ML Kit | Moderate | 93 | 92 | 91 | 93 | 1 / 2 | 1 |
| ML Kit | Strong | 91 | 94 | 91 | 94 | 3 / 0 | .25 |
| Vision | Native | 94 | 94 | 94 | 94 | 0 / 0 | 1 |
| Vision | Moderate | 91 | 91 | 93 | 93 | 0 / 0 | 1 |
| Vision | Strong | 92 | 92 | 94 | 94 | 0 / 0 | 1 |

No comparison establishes a general benefit. With so few discordant pairs, small differences remain unresolved. A p value of 1 for zero discordances is a reporting convention. Preserve readable text and test alternate masks before changing version or placement.

[Paired data](pairs.csv) and [group totals](totals.csv) separate the 94 long links, 24 attendance cases, 20 short payloads repeated at four versions and six targeted diagnostics. Gains and losses compare restored with full. P values are exploratory two-sided exact McNemar tests on discordant long-link pairs within each SDK and condition, without multiplicity adjustment. Repeated observations are never pooled for inference. These selected simulations cannot estimate a phone camera's failure rate.

## Why did readers return different strings?

### Legacy JavaScript reader

All 54 wrong strings from qrcode-reader 1.0.4 reproduced verbatim, including 46 on plain controls. In the single-error branch of findErrorLocations, JavaScript treats `new Array(n)` as an array of length n with empty slots. The decoder needs one location, `[n]`. [legacy.mjs](legacy.mjs) changes only this expression in an isolated in-memory copy.

For a version 1 H byte-mode TEST symbol with mask 0 at eight pixels per module, both readers decoded the intact control. Flipping each of the 208 stream bits independently produced 160 correct reads, 16 misses and 32 wrong strings with the original. The variant read all 208 correctly. See [single-bit controls](single-bit.csv).

Across the [9,728 archived inputs](legacy.csv), the variant retained all 7,404 exact reads, corrected all 54 wrong strings and recovered 44 of 2,270 misses. The remaining 2,226 misses show why this reader still needs separate reporting. We retained the original benchmark and used its archived statuses, replaying the original reader on every flagged mismatch. This isolates a reader defect for the observed wrong strings. External scanners may behave differently.

### False Micro QR detection

On 3302v7-p250r120.png, ZXing-C++ 3.2.2 found a Micro QR reading 260 near the upper-right finder. The same result occurred without lettering. A [local sweep](micro.csv) varied eight masks, both artworks, widths 129–137 pixels, five blur radii from 1.10 to 1.30 and five offset settings. The QR family filter yielded four wrong reads in 3,600 trials. Both artworks also returned 157 near the upper-left finder at mask 4, width 129, radius 1.15 and a vertical shift of −0.125 pixel relative to baseline. These are deliberately nearby variants, unsuitable for estimating prevalence.

Restricting the reader to QRCodeModel2 turned all four into misses and preserved 317 exact reads. In the [full panel replay](model2.csv) the narrower filter preserved 8,897 exact reads and 830 misses, converting the one archived wrong read into a miss. This can prevent an unrelated format from being accepted locally. It cannot recover the missing URL or control a user's camera app.

## Reproduction

From the repository root use Python 3.12 and Node 24. To recompute summaries with the saved observations only, install SciPy and run report.py. For full replay use the generator at e90471fb8a7d219ce4298a48da02fc9f40aed932 as in the workflow.

```sh
d=experiments/alignment
python -m pip install scipy==1.17.0
python "$d/report.py"
python -m pip install ./python qrcode==8.3.1 segno==1.6.6 zxing-cpp==3.2.2 Pillow==13.0.0 numpy==2.3.5
npm install --prefix build/compat qrcode-reader@1.0.4
export OPENBLAS_NUM_THREADS=1
python "$d/probes.py" build/alignment
python "$d/legacy.py"
python "$d/micro.py"
python "$d/model2.py"
```

To refresh the platform observations, run [Mobile QR stress and diagnostics](../../.github/workflows/mobile.yml) manually in alignment mode. Extract mlkit.csv and vision.csv from the two scanner artifacts into this directory and rerun report.py. Keep the archived density observations for the shared arms. SDK and OS upgrades may affect results.
