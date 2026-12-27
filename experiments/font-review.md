# Tiny5 selection · Phase 3C.1a

Selected **3.003**, pinned locally. [Source and updates](../assets/fonts/Tiny5/SOURCE.md) · [Paired measurements](font-results.csv)

![Actual glyphs from Tiny5 2.003 and 3.003](font-specimen.svg)

## Evaluation

The 18 paired labels include unchanged controls, digits, punctuation, changed uppercase letters, two-line designs and course labels. Each pair used the same synthetic URL, background, color, resilient profile and byte encoding. Runs alternated font order. Both engines ran concurrently. Times measure a single generation per case with fonts already loaded and are descriptive only. The original engines read BDF directly during this comparison.

All 72 clean images decoded exactly in ZXing-C++. For a common test across engines, each selected matrix was rendered at scale 16 with border 4, then subjected to the same six Pillow degradation samples and ZXing-C++ checks. Each pass counts once. These samples overlap the Python ranker's tests. This is a comparison of simulated scans, not independent physical validation.

| Engine | Font | Clean | Degraded | Median generation |
|---|---|---:|---:|---:|
| Python | 2.003 | 18/18 | 99/108 | 342 ms |
| Python | 3.003 | 18/18 | 99/108 | 359 ms |
| JavaScript | 2.003 | 18/18 | 93/108 | 284 ms |
| JavaScript | 3.003 | 18/18 | 93/108 | 295 ms |

Only GEOG 003 increased from version 5 to 6 in both implementations. No correction level changed. JavaScript changed masks on GEOG 003 and JULY. Python selected the same mask numbers. Equal total passes do not establish equivalent scan rates for all designs.

## Distribution

| Standalone minified script | Bytes | Gzip level 9 |
|---|---:|---:|
| 2.003 raw BDF | 379891 | 83625 |
| 3.003 raw BDF | 688425 | 111125 |
| 3.003 compact | 290643 | 90140 |

The BDF grows from 187255 to 464937 bytes. The generated resource is 119781 bytes. Every one of the 4044 encoded glyphs was compared with the original parser in both languages, including placement, width, height, advance and pixel rows. The previous font had 1654 encoded glyphs. Additional code points do not imply full shaping or bidirectional text layout.

## Reproduction

Use the repository root on Linux, with Python dependencies installed, Node dependencies installed via npm ci and full Git history available. The benchmark uses the pre-migration engines from commit e42968f and local source files. Use a fresh build directory for each comparison.

```sh
npm run build
mkdir -p build/base
git archive e42968f:javascript src | tar -x -C build/base
git archive e42968f:python/src imprintqr | tar -x -C build/base
cp build/base/imprintqr/Tiny5.bdf build/2.003.bdf
cp assets/fonts/Tiny5/Tiny5.bdf build/3.003.bdf
node experiments/font-bench.mjs &
job=$!
while [ ! -f build/font-cases.json ] && kill -0 "$job" 2>/dev/null; do sleep 1; done
PYTHONPATH=build/base python experiments/font-bench.py
wait "$job"
node experiments/font-parity.mjs
PYTHONPATH=python/src python experiments/font-parity.py
PYTHONPATH=python/src python experiments/font-specimen.py
```
