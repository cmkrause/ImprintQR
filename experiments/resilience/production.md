# Phase 3E.4c.3 · Independent implementations

Algorithm 0.5 replaces simulated mask scoring in the two library generators. The [specification](../../specification/algorithm.md) defines profile order, minimum reserve, native-reader checks and bounded recovery. Each library implements its own traversal and interleaving. JavaScript uses the pinned qrcode encoder's internal block tables. Python uses qrcode block descriptors even when Segno supplies the grid. Recheck these interfaces after dependency updates.

## Development verification

- Both implementations matched the [one-word prototype](strict.md) on 216/216 development inputs with default resilient byte encoding. Version, level, mask, weakest margin and damaged word count agreed on every input.
- Each generator wrote both formats at 16 pixels per module with a four-module border. All 864 files verified at export. For each design the two reopened PNGs and two SVGs rasterized with CairoSVG had equal dimensions and identical RGB bytes. Both independent readers recovered the exact payload from each distinct raster.
- A separate deterministic sparse flip pattern produced identical damage counts and margins in both implementations for all 40 versions × four correction levels. This samples the mappings and does not exhaust all possible damage patterns.
- Fast and resilient both rejected a version-5 ceiling on the gray GEOG001 fixture and recovered at version 6 when permitted. Tests also cover nondefault sizes, malformed imports, destination mismatch, offline browser operation and locally installed packages.

Only the default resilient profile underwent the full paired export sweep. The 72 reserved designs remain unused. Each library uses one reader at runtime. This avoids adding a second reader to each distribution. Actual scanner performance, independent validation, fixed-footprint readability and performance benchmarks remain open. Test at the intended physical size. Profile 0.4 comparison scripts and measurements refer to the source at commit 5a571f855edd014c5863effd8d14a04d57e4ceae.

## Reproduce

Use the [sweep environment](README.md) with Node 24, Python 3.12, CairoSVG 2.9.1 and system Cairo. Run from the repository root after npm ci and npm run build. The production scripts write generated artifacts only under build/production.

```sh
export PYTHONPATH=python/src
python experiments/resilience/layouts.py
python experiments/resilience/production.py
node experiments/resilience/production.mjs
python experiments/resilience/production.py --check
```
