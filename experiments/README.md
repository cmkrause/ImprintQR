# Encoder and mask experiments

> Historical results reflect the settings tested at the time. See [current API defaults](../README.md#shared-options) for new projects.

These probes use the three shared fixtures in their original order. Run from the repository root with Node 24 and Python 3.12 in an isolated environment.

```sh
npm ci
npm run build
python -m pip install ./python segno==1.6.6 zxing-cpp==3.2.2 playwright
python -m playwright install chromium
python experiments/padding.py
node experiments/compare.mjs
python experiments/compare.py
```

Set CHROME to use an existing Chromium executable. The probe bundles are generated in the ignored build directory. Production code is unchanged.

## Why the selected versions differed

We tested all eight masks at H for box versions 3 and 4, boxes version 6 and outline versions 5 and 6. Across 40 combinations, ink and background masks matched. Applying both compositors to the same input matrix yielded identical RGBA bytes. The unlettered matrices differed in all 40 comparisons.

For these byte-mode inputs the terminator ends on a byte boundary. Segno 1.6.6 adds eight zero bits at that boundary. Skipping that step only for already aligned streams in a scoped Python experiment produced **40 of 40 identical raw matrices** with qrcode 1.5.4. This diagnostic touches a private dependency function in the test process only. Avoid relying on that patch in a release. Other payloads may also differ in segmentation or encoding.

Each list in the probe output reports passing mask indices. The first four lists use the JS encoder and the last four use Segno. Within each group the order is jsQR at 4 and 16 pixels per module, then ZXing-C++ at 4 and 16. All four agreed for every fixed image source.

| Case / version | JS encoder | Segno |
|---|---|---|
| box 3 | none | 0 |
| box 4 | 0, 2, 4, 6 | 0, 2, 4, 6 |
| boxes 6 | all | all |
| outline 5 | 5 | none |
| outline 6 | all | all |

This explains the version differences in these fixtures. Ranking can still change the selected mask after clean acceptance.

## Browser timing

Headless Chromium 158.0.8127.0, one warm-up per path and seven measured calls per path, alternating order. Times cover generation inside the browser, excluding startup and UI painting.

| Fixture | Current median | Prototype median | Mask change |
|---|---:|---:|---|
| box | 283 ms | 566 ms | 0 to 0 |
| boxes | 602 ms | 1056 ms | 0 to 2 |
| outline | 138 ms | 197 ms | 5 to 5 |

The JS probe evaluates the six Python profile settings using Canvas resampling, rotation and blur with jsQR. It rechecks the first successful candidate, considers later masks, and breaks equal scores by mask number. Canvas filtering differs from Pillow and the prototype omits Python's penalty tie-break. These are feasibility timings, not equivalent implementations or physical scan tests. The outline case has only one clean candidate, so ranking cannot improve selection there.

Keep fast previews. For export, test scoring only when there are multiple clean candidates, reuse the initial validation, and benchmark independent scan success on more inputs and devices before adopting it. For reproducible grids, prefer a supported shared encoding policy with fixture tests over changing a dependency at runtime.
