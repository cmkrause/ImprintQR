# Phase 3D · Package and decoder validation

## Installation

On Linux, the Python source archive built a wheel that installed with its dependencies in a fresh Python 3.12.16 virtual environment. pip check passed. The Python suite also passed on a separate 3.13.5 installation. The npm tarball installed offline with scripts disabled in an empty project. Node 24.24.0 ran the ES module and TypeScript 5.9.3 compiled the client using strict NodeNext resolution. A Playwright Chromium 158 session with networking disabled loaded just the standalone script from the installed package, drew a canvas and reopened both editable formats without a network request.

The package tests exchange PNG and SVG designs between the installed libraries, checking Unicode destinations, styles, sizing, constraints and metadata exclusion. An unsupported glyph in an imprint is a separate case from Unicode in encoded data. Tests include combining characters, CJK text, emoji, controls, spaces and invalid surrogates.

At the exact byte-mode limits both libraries generated ordinary symbols. Each rejected one extra byte under the same constraints.

| Version | Minimum correction | Payload bytes |
|---|---|---:|
| 1 | H | 7 |
| 1 | L | 17 |
| 40 | H | 1273 |
| 40 | L | 2953 |

These capacities apply to single byte segments without lettering. The [fixed grids](../test-vectors/byte-grids.json) were captured from the Python encoder and cross-checked against the npm encoder. They cover four explicit version, correction and mask combinations. Their purpose is regression detection. Decoder selection can still differ.

## Independent decoder comparison

Each implementation generated 16 paired cases under both profiles with byte encoding. Python results went to jsQR and JavaScript results to ZXing-C++. Both used the same Pillow resize, rotation and blur routine, with the six [specified samples](../specification/algorithm.md) applied to each 16-pixel-per-module image. The [raw results](decoder-results.csv) count exact payload recovery, with one point per successful sample. Cases include multiline labels, varied colors and clearing modes, course URLs, long inputs and Unicode.

| Generator → decoder | Profile | Clean | Degraded |
|---|---|---:|---:|
| Python → jsQR | fast | 16/16 | 67/96 |
| Python → jsQR | resilient | 16/16 | 65/96 |
| JavaScript → ZXing-C++ | fast | 16/16 | 86/96 |
| JavaScript → ZXing-C++ | resilient | 16/16 | 84/96 |

All clean designs passed. Both profiles also passed every sample at the first four degradation settings. The differences occurred in the last two, at two pixels per module. Resilient scores candidates with its own decoder and weighted simulations. Here it had four fewer independent successes overall. This small paired experiment provides no evidence of a general scan advantage. Different receiving decoders make the two generator totals unsuitable for ranking the languages. Do not infer camera or print reliability from these results. Keep the profiles available and compare paired prints before choosing a release default.

## Reproduction

From the repository root install Python build, setuptools 77.0.3 or later, Playwright with Chromium and the local Python package. Run the following with Node 24 and npm available. The package test uses pip to install runtime dependencies and makes no uploads.

```sh
npm ci
npm run build
npm test
python -m unittest discover -s python/tests
python tools/check_notices.py
python tools/validate_packages.py
python javascript/browser_test.py
python javascript/interop_test.py
python javascript/import_test.py
node experiments/ranking.mjs
python experiments/decoder-sweep.py
```

The final command overwrites the CSV. Set CHROME for a custom Chromium executable. Additional Python CI jobs cover Windows, macOS and the Python version endpoints. Local checks do not establish those platforms or mobile support.
