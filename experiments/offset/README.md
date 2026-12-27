# Phase 3E.5b · How far should the imprint move?

Try every eligible centered mask first. If clean compatibility still fails, investigate moving the entire imprint along one axis by at most two modules. Keep this optional pending a portable trigger. No production settings changed.

[Compare the four moved designs at full resolution](comparison.svg)

![Original centered designs beside the selected alternatives](comparison.svg)

The text lines move together. Every foreground and required background module was checked. YES and TEST move one left, ROW/B moves one up, and N/E/W moves two down. The last move is conspicuous on a 29-module grid. Only this last comparison holds the mask constant. Pixel preservation does not establish equal perceived readability.

## Results

We reused the 72 historical resilient designs and [12 reader configurations](../compatibility/README.md). Each design has 36 clean checks and 192 paired simulations. Counts include related readers and repeated transformations. These are exploratory comparisons on known examples.

| Selection | Moved | All clean per design / 72 | Exact clean / 2,592 | Exact simulated / 13,824 |
|---|---:|---:|---:|---:|
| Current resilient | 0 | 37 | 2,449 | 10,122 |
| Retry centered masks | 0 | 40 | 2,466 | 10,122 |
| Allow one module | 3 | 41 | 2,484 | 10,137 |
| Allow two along axes | 4 | 42 | 2,490 | 10,154 |
| Radius two including diagonals | 4 | 42 | 2,490 | 10,154 |
| Three along axes or radius three | 4 | 42 | 2,490 | 10,154 |

The wider screen in wide.csv tests ZBar and both OpenCV detectors at 8, 4 and 16 pixels per module. The original passed for 61 designs. Five more passed after changing only the centered mask, then four with movement. Cases 32 and 44 still failed. We kept the original on exhaustion to expose misses in the totals. The two primary readers remained exact on 432/432 clean checks. Over all readers at a fixed 144 pixels, simulation successes rose from 5,049 to 5,066 out of 6,912. The remainder use variable resolution.

The screen favors its own readers. WeChat clean reads fell from 212 to 209 out of 216. In case 47 a centered mask change dropped the full panel from 34 to 32. Cases 20 and 35 reached 35/36 each. Cases 59 and 60 reached 36/36 each. Among the four moved designs, simulated reads changed by +18, −2, −1 and +17 respectively. Avoid promising broad camera improvements.

## Search and timing

Hold version and correction fixed. Encode eight masks once and reuse them. Reject out-of-bounds placements and those with fewer than one spare correctable codeword in any block. Try the original, then other centered masks, then offsets by increasing squared distance with x then y breaking ties. Within a position prefer the highest reserve, then fewest damaged codewords, then lowest mask. Select the first screen pass. No physical scan or production export certification is implied.

The initial search.csv screen uses only scale 8 and one ranked mask per shifted position. It reached 67/72 on the three-reader, three-size check with an axis limit of two, versus 70/72 with the wider search. Its decoder-free alternative requires two additional spare codewords and no more damaged words. At axis limit two it moved 14 designs and achieved 2,450 clean and 10,219 simulated successes. This barely improved clean totals and moved many more imprints. Reject that trigger for now.

| Exhaustive scoring | Positions | Python median ms | Node median ms |
|---|---:|---:|---:|
| Center | 1 | 10.67 | 0.82 |
| Axis one | 5 | 28.77 | 1.48 |
| Axis two | 9 | 46.17 | 2.32 |
| Radius two | 13 | 64.84 | 3.06 |
| Axis three | 13 | 65.44 | 3.04 |
| Radius three | 29 | 139.36 | 6.36 |

These measure encoding plus painting and scoring at a known version and level. They exclude decoder time, layout preparation, export and version discovery. Python sums measured per-position costs from a shared sweep with four workers. Node uses the median of three runs per design. Compare limits within each runtime. A lazy implementation could skip shifted scoring for 66/72 here, but the extra reader checks themselves can be expensive. Neither library currently includes this screen. Test the actual latency of a portable trigger before adoption.

## Reproduce

From the repository root use the [compatibility setup](../compatibility/README.md), npm ci and the following commands. The report also runs directly from saved CSVs with standard Python. The gallery uses the instrumented build produced by bench.mjs and checks original RGBA files if present.

```sh
export PYTHONPATH=python/src
node experiments/offset/bench.mjs
python experiments/offset/search.py
python experiments/offset/search.py --wide
python experiments/offset/evaluate.py
python experiments/offset/evaluate.py --wide
python experiments/offset/report.py
node experiments/offset/gallery.mjs
```

The two checks files store only new selections. Join on id, mask, x and y, using historical resilient scores for unchanged grids. Report columns give moved designs, unanimous designs, exact clean checks, exact simulations, three-reader passes and primary clean checks. The blocks cover the initial screen, decoder-free alternative and wider screen. Preserve score strings including leading zeros.
