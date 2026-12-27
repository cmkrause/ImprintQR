# Phase 3E.1–3 · How much can mask selection improve scanning?
**Keep fast as the benchmark.** The present resilient ranking has no clear general advantage. Mask choice still offers enough potential to justify a focused ranking experiment before changing symbol size.

| Selector | Python → jsQR | JavaScript → ZXing-C++ |
|---|---:|---:|
| Fast | 3,072 | 3,362 |
| Current resilient | 3,061 | 3,370 |
| Lowest penalty | 3,061 | 3,367 |
| Uniform viable mask (expected) | 3,062.8 | 3,357.5 |
| Best single mask in hindsight for that decoder | 3,195 | 3,402 |
| Best combined mask with both clean checks | 3,192 | 3,391 |

Each column has 3,456 stressed reads per selector. Both libraries reached the same level in all 216 cases. The sweep covers 1,728 grids and 58,752 decoder calls including clean checks, with zero wrong payloads. The same grids are reused across selectors. Only 15 designs per library had one viable mask and 160 had eight. Stressed cross-decoder scores varied among viable masks for 165 Python and 56 JavaScript designs.

| Engine and regime | Fast | Resilient | Cross-decoder ceiling |
|---|---:|---:|---:|
| Python, scaled | 1,521 | 1,519 | 1,589 |
| Python, fixed | 1,551 | 1,542 | 1,606 |
| JavaScript, scaled | 1,697 | 1,706 | 1,714 |
| JavaScript, fixed | 1,665 | 1,664 | 1,688 |

Each row has 1,728 trials. On the generating library's own decoder, fast versus resilient scored 3,373 versus 3,362 for Python and 3,064 versus 3,070 for JavaScript. Cross-decoder gains versus losses by design were 35 versus 50 and 9 versus 15 respectively. Descriptive 95% bootstrap intervals for the cross-decoder difference in percentage points were −1.07 to +0.43 and −0.32 to +0.93 (10,000 paired draws resampling 36 label clusters). These describe sensitivity to the synthetic mix.

**Clean reads matter.** Both resilient outputs and Python fast passed all 216 cross-checks. JavaScript fast passed 215. On design 78 (gray WIFI), mask 0 passed jsQR and failed ZXing at all three clean scales tested (4, 8 and 16). Mask 1 passed both throughout. This one design contributed +11 stressed reads to JavaScript resilient's net +8. Retain it in the primary totals. Without it the difference is −3.

**Next experiment.** Perfect retrospective mask choices could avoid 123/384 Python failures and 40/94 JavaScript failures. Even a single combined choice per design preserving all clean reads could avoid 120 and 29. Long form URLs alone account for 54 and 17 of the respective single-decoder opportunities. Fixed-size blur defeated even the selected cross-decoder ceiling masks on 36 and 24 designs. Check density before expanding versions.


## Design and split

The [generator](cases.py) fixes 36 development labels and 12 reserved labels, ranging from one character to three lines. Each gets six distinct payloads (short token, URL, attendance URL, numeric string, Unicode URL and long form URL). The resulting 216 development and 72 holdout designs have separate seeds, labels and destinations. Both use the same template families. Background and ink vary on a schedule, so subgroup differences cannot isolate causal effects. Only development designs went through generation or decoding.

## Measurement

Run each library's default resilient profile. Instrument a temporary JS build to record viable masks. At each engine's first passing version and correction level, reconstruct all eight byte-mode masks with the Python encoder. Verify both winning RGB grids byte for byte, the Python viable count and the JS viable list. Clean tests use production settings (ZXing-C++ at 16 pixels per module and jsQR at four). The clean cross-check therefore changes rendering scale as well as decoder.

Both decoders then see the same 16 stressed images per mask. Start with eight pixels per module and four quiet modules. First vary the output with symbol size (draw 2.35–3.35 pixels per module, round total side to an integer). Then hold the entire side at 144 pixels, a proxy for fixed display or print size at a given camera resolution. For each regime, use Lanczos downsampling and a shared random shift of up to half a pixel per axis. Apply these eight conditions separately in order.

1. Resampling and registration alone
2. Gaussian blur, radius 0.83 output pixels
3. Perspective skew (0.19 projective coefficient in normalized coordinates)
4. Ink spread (3×3 minimum before downsampling)
5. Ink loss (3×3 maximum before downsampling)
6. Three-pixel horizontal motion average
7. 36% contrast with a horizontal brightness gradient
8. Gaussian noise (standard deviation 25) plus JPEG quality 32

Seeds depend only on design ID. Each stress gets equal weight. This tests one realization per design and condition. It does not estimate camera success probabilities or cover all combinations of stress.

## Reading the results

[masks.csv](masks.csv) stores one row per design, level and mask. Each decoder string starts with clean, then the eight scaled and eight fixed outcomes. 1 means exact payload, 0 no read and X a different payload. Winner columns identify the production resilient mask at the applicable level. Restrict each engine to masks passing its own clean check. Fast takes the first, penalty takes the lowest post-overlay cost then lowest mask, and random is the exact uniform expectation over viable masks.

The cross-decoder ceiling chooses **one** viable mask per design after seeing all 16 results on the other decoder. It cannot switch masks between conditions. This optimistic bound may sacrifice clean cross-reads. The guarded dual score instead maximizes combined stressed successes among masks passing both clean checks where possible. Neither retrospective choice is deployable.

## Reproduction

Run from the repository root on Linux with Node 24 and Python 3.12. The report alone needs NumPy and the committed CSV. For a fresh sweep start with an empty build/3e directory. Cached cases are reused, so clear that experiment directory when changing code or inputs.

```sh
python -m pip install numpy==2.3.5
python experiments/resilience/report.py

npm ci
npm run build
python -m pip install qrcode==8.3.1 segno==1.6.6 Pillow==13.0.0 zxing-cpp==3.2.2
export PYTHONPATH=python/src
mkdir -p build/3e
python experiments/resilience/cases.py
node experiments/resilience/select.mjs
python experiments/resilience/winners.py
python experiments/resilience/sweep.py
python experiments/resilience/report.py --collect
python experiments/resilience/check78.py
```
