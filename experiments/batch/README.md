# Phase 3E.5f · Selection 0.6

The public API uses one centered search. Prefer the candidate with the most remaining room in the weakest correction block, then the least codeword damage, then the lowest mask. Lettering stays fixed. The historical fast baseline remains available in [the 3E.5e revision](https://github.com/cmkrause/ImprintQR/tree/3f624c9756bbad4bae0898d0ba66dc804f6b407d). Run pre-0.6 experiments at their recorded revisions because they may require the old API.

## Synthetic attendance batch

Each runtime generated 200 distinct ASCII attendance URLs. The imprint alternated between 001 and GEOG above 001. Both used line backgrounds and default scale, quiet zone and search limits. Every exported PNG decoded to its exact expected text and bytes in an independent ZXing C++ readback. All 200 pairs agreed on version, level and mask.

| Runtime | 200 generation + PNG operations | Median per code | 95th percentile |
|---|---:|---:|---:|
| Python 3.12.16 | 19.01 s | 94.8 ms | 180.6 ms |
| Chromium 158.0.8127.0 | 36.99 s | 175.6 ms | 308.2 ms |

The single-line median was 48.2 ms in Python and 132.9 ms in Chromium. The two-line median was 130.7 ms and 217.7 ms respectively. The timings sum sequential, warmed generation and PNG export calls including internal verification. They exclude disk writes, test harness transfers and the separate readback. Other work shared the host during this run. Treat the numbers as approximate, with no inference about phones or print reliability.

The 36 previous development cases reproduced the earlier ranked selections with identical Python and JavaScript grids. The separate package tests cover editable PNG and SVG exchange, capacity, declarations, browser behavior and installed distributions.

## Reproduce

After installing the Python package and Playwright, run npm ci and npm run build. Install Playwright Chromium or set CHROME to the browser executable. Run from the repository root.

```sh
python experiments/batch/regression.py
python experiments/batch/run.py
python experiments/batch/report.py
```

The JavaScript build uses [an esbuild adapter](../../tools/eci.mjs) to extend the pinned qrcode byte writer in memory. The guard rejects an unexpected dependency version or source layout. Build from the repository entry point so the library and Studio use the same ECI-aware bundle. The Python encoder shares the UTF-8 payload and parity stream across all eight masks. No external decoder panel or automatic offset is part of selection.
