# 4J.1–3 · Which changes earn a place in 0.8?

**Keep 0.7 as the default.** Prototype extra encodings only when an explicit version ceiling would otherwise leave the user with no code. Show sizing guidance independently. Do not ask people to compare masks.

[Baseline](https://github.com/cmkrause/ImprintQR/commit/c4361f61cf665a829157814821428be196f9ad8d) · [Paired outcomes](paired.csv) · [Rendering controls](geometry.csv) · [Size-constrained alternatives](rescue.csv) · [All trials](trial.csv) · [Corpus and reproduction](REPLAY.md)

## What we measured

164 unique HTTP(S) payloads from five QR collections, 115 hostnames, median 29 bytes, range 18–205. Only seven were at least 100 bytes. A second sample contains 24 longer public QR-tagged campaign URLs on 20 hosts, median 106 bytes, range 81–211. A tag does not prove the full string was encoded directly. Neither sample is a frequency-weighted survey of scans. Archives include test fixtures, damaged examples and public images. Deduplication and successful decoding affect the mix. No generated URLs or private attendance links.

Each URL gets one single-line and one two-line design chosen by its hash from eight labels, three backgrounds and four colors. Every comparison keeps the exact destination and artwork instructions. All 376 requests succeeded with unrestricted 0.7. Results count **designs**, with two related observations per URL. A read succeeds only on exact payload equality. No wrong strings were recorded by the reported readers. ZXing-C++ is also the Python gate, so its clean result is expected.

## Four-reader agreement

Number read exactly by ZXing-C++, ZBar, OpenCV and jsQR on the same image. Clean uses 4 px/module. Fixed widths include the border and use Gaussian blur radius 0.83 output pixels. The last column holds sampling at 3 px/module with that same blur. These are desktop software tests, not phone success rates.

| Cohort and rule | Clean | 144 px | 192 px | 3 px/module |
|---|---:|---:|---:|---:|
| Archive 0.7 (328) | 318 | 88 | 288 | 186 |
| Expanded encoding pool | 315 | 104 | 282 | 185 |
| Change only for higher reserve | 320 | 97 | 288 | 182 |
| Grow one version for reserve | 319 | 142 | 296 | 246 |
| Campaign 0.7 (48) | 38 | 2 | 36 | 26 |
| Expanded encoding pool | 40 | 4 | 37 | 27 |
| Change only for higher reserve | 38 | 4 | 36 | 26 |
| Grow one version for reserve | 35 | 2 | 29 | 28 |

Read the individual results before interpreting the totals. At 144 px the archive baseline had 328 ZXing, 327 jsQR, 304 ZBar and only 88 OpenCV successes. OpenCV read 300/328 matched plain grids at the same width. This extreme reader sensitivity makes the absolute rates inappropriate for estimating real-world success. No fresh ML Kit, Vision, camera or printed measurements were made.

## 4J.1 · Use encoding diversity to recover a rejected design

Compare single byte, optimal numeric/alphanumeric/byte segmentation, numeric plus byte optimization, and two byte segments split at 25%, 50% or 75% of the ASCII string. Deduplicate segment sequences. At fixed version and correction, evaluate eight masks per fitting extra stream, 9,720 additional masks. Retain the highest 0.7-ranked verified mask per representation. The expanded pool prefers greater nominal weakest-block reserve then fewer damaged codewords, retaining the earlier stream on ties. All candidates keep the three-cutoff eligibility rule and Python validation at eight sizes. The restricted rule keeps 0.7 on any reserve tie.

- Pool selection changed 198/328 archive and 26/48 campaign designs. Mean nominal reserve rose from 2.80 to 3.08 and 2.75 to 3.06. Archive clean agreement gained seven designs and lost ten. At 192 px it gained eight and lost fourteen.
- Switching only when reserve increases changed 82 and 15 designs. Archive clean gained four and lost two. At 3 px/module it gained five and lost nine. A higher reserve alone cannot justify replacing a working code.
- With hindsight among ranked stream winners, three-reader agreement at 144 px could reach 149/328 from 88. This is an opportunity bound for these winners. It excludes unselected masks and jsQR. It is not an implementable rule.
- Minimum-bit encoding saved bits on 84 archive and 14 campaign designs. It newly opened capacity one version down for 14 and four. Only seven and three of those passed structural and Python verification. See [compact.csv](compact.csv).

### Test the useful exception

For each design, force a ceiling one version below its 0.7 result. At that smaller version keep the original correction level and test the same segmentation pool. Count a rescue only if the standard stream fails. Combined segmentation recovered **25/328 archive and 3/48 campaign designs**, covering 25 distinct URLs. The winners used 18 two-byte-segment splits, nine mixed optimizer results and one numeric/byte optimizer result.

[Direct replay](limits.csv) confirmed 0.7 rejected all 28 at this ceiling, both with default minimum correction and with the original selected level as minimum. All 28 alternatives decoded exactly at 3, 4, 5, 6, 8, 10, 12 and 16 px/module in both ZXing and [jsQR](extra.csv). ZBar also passed all. OpenCV missed at least one size on two designs. Only six maintained or improved the original spare count. Keeping the same EC letter does not guarantee the same remaining capacity. These are deliberately constructed constraints, not a population estimate of generation failures.

**Proposed implementation.** Exhaust 0.7 first. Only on capacity or verification failure under an explicit maximum, retry deterministic alternate streams at that ceiling. Respect the caller's correction floor and the existing recovery floor, preserve all validation and artwork checks, and leave successful 0.7 outputs byte-for-byte unchanged. The study used the unconstrained EC as a reference. A real fallback must establish its floor without depending on an unconstrained result. Preserve the selected stream for editable design replay. Limit this first prototype to ASCII, keep ECI and Unicode unchanged. Validate independently on new naturally constrained requests before adoption.

## 4J.2 · Avoid automatic growth

At v−1 through v+2, try all L/M/Q/H levels other than the baseline combination with ordinary byte encoding. Lower correction is diagnostic. There were 2,227 additional qualifying version/level winners. The automatic challenger only grows to v+1, never decreases correction and requires two extra spare words. Among qualifying options prefer reserve, fewer damaged words, lower mask then higher EC.

It grew 248/328 archive and 29/48 campaign designs. The archive 144 px headline hides incompatible outcomes. OpenCV gained 64 and lost eight, ZBar gained six and lost thirteen, jsQR lost three and ZXing lost one. Campaign agreement at 192 px lost ten while recovering three. Larger symbols also shrink lettering at fixed width. **Do not use reserve-driven growth as a default.**

## 4J.3 · Give users a dimension they can act on

Going from 144 to 192 px with unchanged 0.7 grids recovered 204 archive designs and lost four. Campaigns recovered 34 and lost none. The paired changes in agreement are +61.0 and +70.8 percentage points. Descriptive 95% bootstrap intervals resampling URLs with both layouts together are +55.8 to +65.9 and +58.3 to +83.3. They describe these samples and rendering pipeline only.

The [Python](size.py) and [JavaScript](size.mjs) experimental helpers agree on 1,127 checks. Report total modules including actual border, effective pitch from the smaller side and a four-pixel starting target. Show stronger guidance below three. At four still recommend testing. Unknown placement dimensions stay unknown. A version 8 grid with border four needs 228 pixels to reach that target. Increasing export resolution without enlarging the displayed footprint may do nothing for a distant viewer.

On archive designs, three-reader agreement at moderate blur rose from 188 to 310 when moving from three to four pixels per module. Under strong blur at four it fell to 104 and a half-pixel shift reduced that to 63. At 144 px changing from bicubic affine sampling to Lanczos resize changed agreement from 88 to 20. Test the final exported and placed image. No universal minimum or automatic resampling preference follows.

## Decision for the next experiment

Freeze a failure-only fallback and a sizing helper. Test natural version limits on unseen domains, longer forms and attendance URLs, with a separate international regression set. Check full library parity, exact reopen, per-reader losses, tail latency and physical readability before shipping. Treat the 4,509 matching raw Python and Node matrices as encoder checks only. Median incremental pool search times in this parallel harness were 79 ms for archive designs and 184 ms for campaigns. Timing excludes reader scoring and is not a browser benchmark. Existing releases, Studio and selection 0.7 are unchanged.
