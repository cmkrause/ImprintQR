# Mask ranking and encoder compatibility

> Historical results reflect the settings tested at the time. See [current API defaults](../README.md#shared-options) for new projects.

## Reproduction

Use the [browser experiment setup](README.md), including the probe build. Install Python qrcode 8.3.1 alongside the other experimental dependencies. Run from the repository root.

```sh
python experiments/encoder.py
python experiments/sweep.py
python experiments/summary.py
```

The sweep replaces [results.csv](results.csv). Each row records the mode, pipe-separated lines, color, extra URL characters, selected version and error correction, mask indices, elapsed milliseconds, and two strings of scan results. Each string starts with the clean result followed by six simulated conditions in the order below. A 1 means the exact input URL was recovered.

## Design

The sweep crosses three backgrounds, four labels (two single-line and two multiline), three ink colors and three URL lengths. The URLs are synthetic and share a prefix. Single-line box and boxes have equivalent geometry. The 108 inputs are paired comparisons, not 108 independent random samples of real usage.

The browser first runs the existing generator. The prototype reuses its result, rechecks that mask and tests later masks at the same version and correction level. It scores passing masks with the [six original profiles](../specification/algorithm.md) using Canvas and jsQR. The lowest mask number wins ties. Total elapsed time includes the initial search. Each input was timed once in headless Chromium, so these are workload medians. Device performance will vary.

The evaluator uses separate Pillow rendering and ZXing-C++ decoding. Clean samples use 12 pixels per module and a four-module margin. Each simulated sample starts from the clean render with Lanczos resizing, bicubic rotation on white and Gaussian blur. These conditions differ from those used to rank masks.

| Pixels per module | Rotation in degrees | Blur radius in pixels |
|---:|---:|---:|
|4|2|0.8|
|3|-3|0.75|
|2.5|1.5|0.65|
|2|-2|0.55|
|3.5|4|1|
|2.25|-4|0.8|

## Encoder experiment

Python qrcode 8.3.1 and npm qrcode 1.5.4 produced identical raw matrices for all 384 combinations of four payloads, versions 6, 10 and 15, four correction levels and eight masks. The inputs include a numeric suffix and an accented character. Both encoders used one explicit UTF-8 byte segment via public APIs. No dependency patch was needed.

The comparison covers raw modules only. Byte mode can require larger symbols than automatic segmentation, especially for numeric data. Before switching, measure capacity and speed, validate Unicode recovery and check existing Python output compatibility. Keep the original Segno implementation available for exact reprints.

## Results

Both paths passed 108/108 clean checks. Ranking changed 42 masks. Across all six degraded conditions, two inputs improved, one regressed and 105 had the same pass count.

| Mode | Fast | Ranked |
|---|---:|---:|
| Box |203/216|207/216|
| Boxes |199/216|202/216|
| Outline |200/216|200/216|
| Overall |602/648|609/648|

Median elapsed time was 122 ms for the first passing mask and 361.5 ms including ranking. Median paired overhead was 232 ms. Retain the fast Studio default while testing harder and more varied cases. A 1.08 percentage point gain concentrated in so few inputs offers limited evidence for changing the default. See the [roadmap](../NEXT_STEPS.md).

Both improvements were the same orange A with 24 extra URL characters under equivalent single-line backgrounds. The regression was the two-line GO / NOW in dark ink with boxes and the shortest URL. Treat the observed benefit as one distinct winning design.
