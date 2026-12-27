# Phase 3E.5d · Centered retries and UTF-8

**Advance explicit UTF-8 labeling for non-ASCII byte mode to package testing. Keep the additional reader screen experimental.** The [plan](PLAN.md) was written before evaluating the fresh designs. The selection criteria apply incrementally. No production code or defaults changed.

## Paired results

| 36 fresh designs | Implicit bytes | UTF-8 ECI | ECI and centered retries |
|---|---:|---:|---:|
| All 12 readers exact at all clean sizes | 9 | 18 | 26 |
| All six screening readers exact at all clean sizes | 17 | 27 | 36 |
| Exact clean checks / 1,296 | 1,176 | 1,235 | 1,252 |
| Nonmatching clean outputs | 84 | 0 | 0 |
| Exact simulations / 6,912 | 4,396 | 4,682 | 4,693 |
| Nonmatching simulated outputs | 377 | 0 | 0 |
| Exact fixed-width simulations / 3,456 | 2,028 | 2,159 | 2,171 |
| Exact simulations outside the screen / 3,456 | 2,095 | 2,324 | 2,313 |

All three arms generated all 36 designs. Each primary reader passed 504/504 checks per arm across scales 3–16. ZXing C++ also checked bytes. A nonmatch means a returned result failed exact comparison. Misses and errors are excluded from that category and still count against success. The final arm had 44 unsuccessful clean checks despite zero nonmatches. These observations cannot guarantee physical scanning.

ECI 26 eliminated 54 clean nonmatches in @nuintun/qrcode and 30 in ZBar. Replay confirmed each ZBar mismatch returned one symbol. The simulation gains were concentrated in those readers. Legacy qrcode-reader lost 15 clean and 41 simulated exact reads with ECI, and OpenCV warned about ECI support. Preserve the unmodified panel as a compatibility check. ASCII output stayed unchanged in the ECI-only arm.

Retry changed nine masks. The six screening configurations gained 22 simulated successes, but the other six lost 11, including losses of six in Java and seven in ZXing JS. The independent-reader criterion failed. Related implementations and repeated transformations do not represent independent phones. No case exhausted the retry screen, leaving no trigger for offset recovery in this run. Keep [placement evidence](../offset/README.md) separate.

Historical case 47 ran outside the 36. The screen chose centered mask 3 instead of 5, improving clean checks from 34 to 36 of 36 but reducing simulated successes from 111 to 101 of 192. Its seed here differs from the earlier study.

## Implementation and limits

Python constructs the ECI bit stream using the [diagnostic encoder](../destinations/probe.py). The TypeScript prototype uses an isolated build of the pinned JavaScript encoder with an ECI prefix and explicit overflow check. The production encoder stays untouched. The first build exposed a correction-level object identity mismatch across bundles. The harness maps levels to the damage scorer's own table before comparing metrics. The completed run matched all 544 fresh candidate grids byte for byte, including color and damage metrics. Python coordinates ranking and screening. The TypeScript harness independently renders and scores candidates and checks jsQR. This is not yet an end-to-end public API implementation.

The boundary test covered L, M, Q and H at versions 1, 9, 10, 26, 27 and 40. Both encoders matched at the largest fitting non-ASCII byte payload and rejected one extra byte in every pair. ZXing C++ verified the plain boundary symbols. The prototype uses Python assertions, so run without optimization. Use explicit capacity errors in package builds.

The synthetic URLs cover nine Unicode examples, including decomposed accents, emoji and mixed scripts. Length, color and text combinations are structured, with no estimate of market prevalence. Level M and prescribed starting versions isolate mask and ECI effects. Five designs grew beyond the starting version in all arms. Versions, rendering and profile choices in production may differ. These cases are now regression data.

## Reproduce

Use the [reader environment](../compatibility/README.md) through copying readers.mjs, install the repository packages with npm ci and run from the repository root.

```sh
export PYTHONPATH=python/src
node experiments/centered/build.mjs
python experiments/centered/boundaries.py
python experiments/centered/study.py
python experiments/centered/replay.py
python experiments/centered/summary.py
```

The summary runs independently using standard Python and results.csv. Each reader string contains clean scales 4, 8 and 16 followed by the same 16 simulations as the compatibility study. The last eight use a fixed 144 pixels. A 1 is exact, 0 is no result, X is a nonmatch and E is an OpenCV error. Duplicate matrices reuse scores within a case. The grids column counts distinct encoder attempts per design across arms and is repeated on each row.
