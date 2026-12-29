# Reproduce the variants study

Run `python experiments/variants/report.py` with Python 3.12 from the repository root to regenerate paired.csv and geometry.csv and check constrained results. No downloads required. Run `python experiments/variants/test_size.py` with Node installed for the shared sizing tests. The other scripts are research tools using internal 0.7 functions.

## Sources

[Manifest](manifest.csv) lists the first 16 hex characters of SHA-256 of the ASCII URL, source and length. The archive payloads may contain opaque IDs. Keep them offline as untrusted data. Do not open destinations or follow redirects. The pipeline uses only source files. No images or raw archive destinations are redistributed.

Use a separate working directory with a data subdirectory. Obtain these pinned public archives.

| File in data | Source | Accepted unique URLs |
|---|---|---:|
| codes.zip | [ABBYY QR annotations via xulihang](https://codeload.github.com/xulihang/barcode-datasets/zip/d4ea626a58f74095a696b29be3483db98f900873) | 53 |
| zx.zip | [ZXing QR blackbox expected text](https://codeload.github.com/zxing/zxing/zip/9ffe6068c4d625d43d137f3dbac864336a472a02) | 11 |
| broken | [Broken QR Codes metadata](https://huggingface.co/datasets/devmandan/broken-qr-codes-104/resolve/bf03cf9d9dd5cdf452eb40a3be0406a3653cd12e/data/metadata.jsonl) | 18 |
| boof.zip | [BoofCV v3 via paulmillr](https://codeload.github.com/paulmillr/qr-code-vectors/zip/879c6b9d1f446d0cea3a4f908077d87902eea34d) | 37 |
| wiki.txt | [Commons image references](commons.csv) decoded by commons.py | 45 |

For Commons, the first 50 image metadata responses in each of Images of QR codes and Photographs of QR codes were sampled. Only sources yielding links are listed. Files can change. The manifest check catches drift. The corpus script keeps the first occurrence of each exact ASCII HTTP(S) string, 300 bytes or less, dotted host, no username, no whitespace. No rewriting, query removal or case normalization. The [campaign supplement](campaigns.txt) contains public strings observed in web search results with QR source or medium tags, manually selected for length and variety. Examples include [Census](https://www.census.gov/), university outreach, event registration, fundraising and product labels. Search snippets can be incomplete or reflect a redirect. No claim of direct scanning or destination safety.

## Fresh software replay

Use an isolated environment with the local Python package and qrcode 8.3.1, segno 1.6.6, Pillow 13.0.0, numpy 2.3.5, zxing-cpp 3.2.2, pyzbar 0.1.9 with system ZBar, opencv-python-headless 5.1.0.95. Install jsqr 1.4.0, qrcode 1.5.4 and pngjs 5.0.0 in a local Node prefix. Set D to the absolute experiments/variants path and NODE_PATH to the prefix's node_modules directory. Keep inputs, frames, streams and decoded source data outside the checkout.

```sh
(cd data && python "$D/boof.py" && python "$D/commons.py" > wiki.txt)
python "$D/corpus.py" data
python "$D/trial.py" 8
node "$D/replay.cjs" > js.csv
python "$D/parity.py" > streams.jsonl
node "$D/replay.cjs" parity
python "$D/compact.py" > compact.csv
python "$D/rescue.py" > rescue.csv
python "$D/limits.py" > limits.csv
node "$D/replay.cjs" extra > extra.csv
```

The original run processed archive and campaign in separate directories and concatenated CSV rows. Order and timings may differ. Use a separate copy of report.py with the six CSVs to recompute summaries. Do not commit streams.jsonl, inputs.csv or frames.

## Data dictionary

- trial.csv uses id and art as the pair key. Names base and plain share the underlying grid. pool indicates the winning stream, grow is the bounded version rule. Other rows are individually verified representation or grid winners. There is no additional reader screening before ranking. The masks and eligible columns count attempted fitting and structurally qualifying matrices for a stream or the extra pool. The grid challenger timing includes exploratory neighbors.
- Reader strings are ZXing, ZBar, OpenCV in order. js.csv adds jsQR for base, pool and grow. 1 means exact, 0 no decoded payload, X different string. ZXing uses the library boolean validator and cannot distinguish nonmatches from misses. OpenCV exceptions count as misses. Clean and rotations use four pixels per module. Widths include four border modules on each side. Start with eight pixels per module, bicubic affine sampling, Gaussian radius 0.83 or 1.20 for strong. Shift is half an output pixel on both axes. Lanczos uses Pillow resize instead of the affine step.
- compact.csv tests payload capacity and verification one version smaller with optimal encoding. rescue.csv expands this to all trial stream families. limits.csv gives direct constrained 0.7 failures and three-reader outcomes at ascending scales. extra.csv contains the corresponding jsQR results.
- Comparisons are exploratory. The strict rule and constrained rescue audit were examined after initial results. No multiplicity adjustment or independent confirmation. Geometry tests check parity, not physical camera readability.
