# Phase 3E.4c.4 · Generation, responsiveness and export costs
**Recommendation.** Proceed to the [reserved validation run](validation-plan.md) with resilient as the candidate. Keep both API profiles for now. The small median gap in this sample is weak evidence for a public speed switch in Studio. Use a persistent worker there if validation passes. Prototype export offloading separately and test it on phones.

## Generation results

Milliseconds, median / 95th percentile. Timer gap is the median of the longest page timer interval in each resilient run.

| Runtime | Build | Fast | Resilient | Timer gap |
|---|---|---:|---:|---:|
| Python | Old 0.4 | 59 / 566 | 383 / 749 | — |
| Python | Strict 0.5 base | 64 / 252 | 107 / 279 | — |
| Python | Optimized 0.5 | 54 / 182 | 63 / 199 | — |
| Chromium | Old 0.4 | 12 / 203 | 279 / 575 | 49 |
| Chromium | Strict 0.5 base | 171 / 292 | 178 / 316 | 101 |
| Chromium | Optimized 0.5 on page | 200 / 339 | 207 / 395 | 45 |
| Chromium | Optimized 0.5 in worker | 175 / 341 | 167 / 333 | 6 |

Python resilient median time fell 41% versus strict base. On the page the more frequent yields traded 16% higher resilient median wall time for a 55% smaller median longest timer interval. The worst interval still reached 224 ms on the page versus 49 ms in the worker. Resilient and fast were close in the worker. Their ordering should not be taken as proof resilient is faster. Legacy fast skipped the new reserve and multi-scale checks, so its low median is not a suitable performance target at the expense of verification.


## Changes under test

- Python builds data and parity once per byte-mode level, reusing the encoder's own mask loop primitive. The alternate Segno path stays separate. One nearest-neighbor resize includes the border. Release the source PNG raster before decoding the serialized result.
- JavaScript expands whole RGBA modules and copies repeated scanlines. PNG compression consumes batches of at most 256 KiB of raw scanlines instead of a full uncompressed RGB buffer. The verification decoder still reads the entire output at native resolution.
- Both engines reuse a candidate's reference decode within a level when recovery would otherwise repeat the identical check. On a page, JavaScript yields between costly checks after roughly 12 ms of work. A single synchronous decoder call can exceed that budget.
- No change to the one-word reserve, selection order, imprint, exact payload checks, export validation or growth limits. The worker is a benchmark prototype only.

## Measurement

Linux x86-64, CPython 3.12.16, Node 24.24.0 and headless Chromium 158.0.8127.0. One host, not a mobile-device estimate. The timing sample deliberately includes difficult recoveries. IDs 0, 78, 109, 127, 38, 170, 51, 165, 28, 112, 89 and 215 give two development designs per payload family. No reserved design was read. One warm-up per profile on ID 7, then three passes with alternating profile order (36 observations per profile per environment). Times include generation and verification, not browser startup, bundle load, painting or exports. The worker timing includes returning transferable module pixels from an already running dedicated worker. The timer statistic is the largest observed interval in a 4 ms page heartbeat during each generation, with a short trailing wait. This is a responsiveness proxy, not a frame or interaction measurement.

The final generation comparisons ran sequentially. VM scheduling, JIT, garbage collection, benchmark order and small sample size can affect results. Use the median and nearest-rank 95th percentile as descriptive statistics. Do not generalize a small difference into a guarantee. The old algorithm performed different checks and could choose different sizes. Compare base and after to isolate implementation changes.

## Large exports

Peak process RSS includes startup, library loading, generation and export in a fresh process per row. One observation per size, format and runtime. The example uses a MENU imprint, the default border and the largest whole module scale fitting 1,024 or 4,096 pixels. Node runs the ECMAScript package. Its memory is not a measurement of Chromium or a phone.

| 4,095 px | Base MiB | After MiB | Base ms | After ms |
|---|---:|---:|---:|---:|
| Python PNG | 317.9 | 189.6 | 1371 | 986 |
| Node PNG | 260.3 | 195.1 | 3165 | 2386 |
| Python SVG | 189.5 | 189.2 | 244 | 216 |
| Node SVG | 191.9 | 179.9 | 1287 | 1035 |

The final raster and decoder still require memory proportional to pixel area, even for SVG. Check mobile limits before encouraging large exports. Generation in a worker does not remove this memory cost.

## Correctness and reproduction

Python matched the pre-optimization generator on all 432 development profile/design pairs for version, correction, mask, diagnostics, attempts and every module. The paired resilient export sweep matched the reference choices and all four RGB renderings per design. Browser timing runs compare chosen masks, version, correction and attempts against the strict baseline. Tests cover all 160 version/level layouts, reused encoding versus independent masks and exact PNG scanlines across batch boundaries.

Use the [development dependencies](../resilience/README.md), Playwright with Chromium, and CairoSVG for the [export comparison](../resilience/production.md). From a checkout with git history, build this version and the two references. Run the timing commands on an otherwise idle machine. The original run used taskset -c 0-2 for generation.

```sh
npm ci && npm run build
mkdir -p build/perf
git worktree add --detach build/perf/old 5a571f855edd014c5863effd8d14a04d57e4ceae
git worktree add --detach build/perf/base 8e6abac5af9f89196fed0fb6b8dc8dcd2477cb49
for ref in old base; do (cd build/perf/$ref && npm ci && npm run build); done
for ref in old base after worker; do python experiments/performance/timing.py "$ref"; done
python experiments/performance/summary.py
for ref in base after; do
  bash experiments/performance/memory.sh "$ref"
  python experiments/performance/check.py "$ref"
done
```

The scripts replace the corresponding CSV files. [Next validation plan](validation-plan.md).
