# ImprintQR

Create QR codes with lettering people can read before they scan. For example, a code can display **MENU** while a phone reads a restaurant URL. The text is part of the rendered image and can differ from the encoded data.

**Development preview.** Try [ImprintQR Studio](https://cmkrause.github.io/ImprintQR/) or install locally from this repository. Registry releases are pending. Test your finished design at its intended size on real devices.

[Examples](https://cmkrause.github.io/ImprintQR/examples.html) · [Guide](https://cmkrause.github.io/ImprintQR/guide.html) · [Developer reference](https://cmkrause.github.io/ImprintQR/developers.html) · [About](https://cmkrause.github.io/ImprintQR/about.html)

Compare all six examples in Block, Lines and Outline. **Close-up** magnifies the imprint. **Edit in Studio** and **Save SVG** use the selected background and the full code.

## Python

From the repository root, run `python -m pip install ./python` in a virtual environment (Python 3.10+).

```python
from imprintqr import generate

qr = generate(data="https://example.com", imprint="MENU", colors="#0054a4", background="outline")
qr.save("menu.png")
print(qr.version, qr.error_correction, qr.mask)
```

For multiple lines, pass a list of strings and either one color or a matching list of colors. The default background is `block`.

## JavaScript and Studio
Studio saves preferences in the current browser. Choose **New** to use your default lettering color, background, export size and editable file preference. The preview size menu and **Editable file** checkbox change only the current design. Opening a design keeps its size and lettering. Each size is validated before download.

With Node 24, run `npm ci` followed by `npm run build` from the repository root. Serve the result with `python -m http.server 8000 --directory dist` and open http://localhost:8000/.

The build emits a typed ES module and a standalone browser script. Copy `javascript/dist/imprintqr.min.js` and the accompanying font license to your site. For example,

```html
<canvas id="code"></canvas>
<script src="./imprintqr.min.js"></script>
<script type="module">
  const qr = await ImprintQR.generate({
    data: "https://example.com", imprint: "MENU", colors: "#0054a4", background: "outline"
  });
  ImprintQR.drawResult(document.querySelector("#code"), qr);
</script>
```

Studio runs the local workspace package in a Web Worker. It checks the preview after a 250 ms pause in editing and uses the same validated result for downloads. Use a current browser with OffscreenCanvas support. The build embeds the same Tiny5 bitmap used by Python. The checked-in compact font is verified against its [pinned source](assets/fonts/Tiny5/SOURCE.md) at build time. See the [font comparison](experiments/font-review.md). To deploy, select GitHub Actions as the Pages source and push Studio changes to main. **Deploy Studio** can also run manually.

## Compatibility helpers

For common Python `qrcode.make` calls, change the import and keep the call. Add `imprint` to opt into lettering.

```python
import imprintqr as qrcode

qrcode.make("https://example.com").save("plain.png")
qrcode.make("https://example.com", imprint="MENU", colors="#0054a4",
            box_size=8, border=4).save("menu.png")
```

With omitted imprint or `imprint=None`, Python delegates to `qrcode.make` and returns its usual image wrapper. Lettered calls return a Pillow image, which supports `save()` directly. Use `generate()` for selection metadata.

For browser code using the Promise API, change the default import. Both functions also work as named exports or on the standalone `ImprintQR` global.

```javascript
import QRCode from "imprintqr";

const canvas = document.querySelector("#code");
await QRCode.toCanvas(canvas, "https://example.com");
const png = await QRCode.toDataURL("https://example.com", {
  imprint: "MENU", colors: "#0054a4", scale: 8, margin: 4
});
```

Both functions accept an optional canvas first, a string payload, then an optional options object. They resolve to the supplied or newly created canvas and an image data URL, respectively. Plain calls use the bundled qrcode browser renderer. Lettered data URLs are PNG. This subset excludes callbacks, segment arrays, Node server rendering and the Python QRCode class.

Lettered calls support `colors`, `background` and `encoding`. JavaScript also supports `onProgress`. Use Python `box_size` and `border` or JavaScript `scale` and `margin` (integer defaults 16 and 4, minimums 1 and 4). Unsupported lettering options raise an exception or reject the Promise. These include fixed versions, correction levels, masks, exact image widths and custom module styling. Remove those constraints to allow automatic selection. Empty lettering is invalid.

## What changed in selection 0.8

ImprintQR keeps the first verified result from the 0.7 search. If a lettered design fails in the default byte mode, 0.8 can try up to five other ways to divide the same ASCII destination into QR segments. This changes the pattern while keeping the destination, lettering and correction floor intact. The retry runs only at a requested maximum version below 40 and stays within the [existing search limits](specification/algorithm.md#selection-and-verification). Plain codes, non-ASCII destinations and `auto` encoding skip it.

For a limited display area, set `max_version` in Python or `maxVersion` in JavaScript when calling `generate()`. New Studio designs use the default ceiling of 40. Studio honors a lower ceiling saved in an imported design. See the [Python example](python/README.md#constrained-designs) and [JavaScript example](javascript/README.md#constrained-designs).

### Validation

Lettered designs must retain at least one correctable codeword per block at three brightness thresholds. Each library checks the destination at multiple scales and verifies PNG and SVG exports at the requested size. The initial search can try up to three larger versions after a clean baseline read, within your limits. Each version adds four modules per side.

In the [independent campus test](experiments/holdout/), both libraries preserved all 492 previously successful grids and recovered 7 of the 108 rejected requests. The other 101 requests could not produce a verified design within their assigned limits. Apple Vision and Google ML Kit each read all 499 generated designs exactly, upright and rotated 180° at four pixels per module. Test the final display or print at the intended distance. Physical validation is still pending.

The earlier [development checks](experiments/external/selection08.md) used 376 previous successes and 28 selected recovery cases. The [next steps](NEXT_STEPS.md) describe the physical pilot.

## Development

- To run browser compatibility checks after building, install Playwright with `python -m pip install playwright`, run `python -m playwright install chromium`, then `python javascript/browser_test.py` and `python javascript/interop_test.py`.
- [Specification](specification/algorithm.md) covers layout, candidate search and validation.
- [Initial audit](specification/audit.md) records differences between the original implementations.
- [Shared cases](test-vectors/cases.json) drive both test suites. After installation and build, run `npm test` and `python -m unittest discover -s python/tests`.
- [Python](python/src/imprintqr), [TypeScript](javascript/src) and [Studio](website) contain the implementations.

Inspired by [Aaron Parecki’s Vanity-QRCODE project](https://aaronparecki.com/2015/10/05/12/fun-with-qr-codes). [Tiny5](https://github.com/Gissio/font_Tiny5) is bundled under the [SIL Open Font License](assets/fonts/Tiny5/OFL.txt). Original ImprintQR code is available under the [MIT License](LICENSE), copyright © 2026 Christopher Krause. Bundled components retain their [third-party licenses](THIRD_PARTY_NOTICES.md). Keep the notices with redistributed builds.

Earlier studies include the [independent 1,000-payload confirmation](experiments/confirmation/), [learned mask comparison](experiments/prediction/), [mask ranking and validator study](experiments/ranking/), [mask and version trials](experiments/alternatives/), [alignment and incorrect-read investigation](experiments/alignment/), [density and sizing study](experiments/density/), [mask and blur comparison](experiments/mask-blur/), [Apple Vision and Google ML Kit study](experiments/mobile/), [1,000-pair reliability study](experiments/paired/), [expanded benchmark](experiments/sweep.md) and [next steps](NEXT_STEPS.md).

## Editable designs

In Studio, choose **Open** or drop one editable PNG or SVG (up to 16 MiB) into the window. Studio checks the file before replacing the current preview. A blocked import leaves the previous validated design available to download. The file name starts with the imprint text or the opened file name. You can change it before downloading either format. Review the destination and edit it to update the preview. To export a plain image, clear **Editable file**. Native exports include the destination and settings by default. Anyone with the file can read them. Image optimizers and screenshots can remove this information.

```python
from imprintqr import generate, load, TextImprint

menu = TextImprint(text="MENU", colors="#05A", background="outline")
qr = generate("https://example.com", menu, min_error_correction="Q")
qr.save("menu.svg", scale=12, border=5)
copy = load("menu.svg").regenerate(data="https://example.org", imprint="ORDER")
copy.save("order.png", metadata=False)
```

```javascript
import { generate, load } from "imprintqr";

const qr = await generate({
  data: "https://example.com",
  imprint: {type: "text", text: "MENU", colors: "#05A", background: "outline"},
  minErrorCorrection: "Q"
});
const png = await qr.toPNG({scale: 12, border: 5});
const restored = await load(png); // Uint8Array or browser File
const order = await restored.regenerate({data: "https://example.org", imprint: "ORDER"});
const svg = order.toSVG({metadata: false});
```

Use Python `to_png()` for bytes and `to_svg()` for a string. JavaScript PNG export needs CompressionStream. Native exports are the editable path. Canvas, raw Pillow images and compatibility helpers produce ordinary images. Only settings are stored. Regeneration can change the pattern. Retain the original for exact reprints. [Format and trust model](specification/design.md).

### Destination checks

Before regenerating, both libraries independently decode the original artwork and compare the decoded string with the editable destination. Studio shows both strings as plain text on mismatch and blocks import. This checks destination consistency only. A matching link can still be unsafe.

- A `DestinationMismatchError` includes `decoded` and `stored`. Recovery cannot override it.
- An `UnverifiedDesignError` includes `stored`. After reviewing that value, explicitly request settings-only recovery with Python `load(path, allow_unverified=True)` or JavaScript `await load(file, {allowUnverified: true})`. This produces a newly validated design. Never enable recovery automatically for untrusted files.
- Unsupported structures and missing settings are rejected. Keep original exports. Editing or recompressing an image with another tool can make it incompatible.

JavaScript PNG import requires DecompressionStream. Run `python javascript/import_test.py` after building and installing the browser-test dependencies. Run `python tools/check_notices.py` with build and setuptools 77.0.3+ to inspect a local wheel and npm tarball without publishing.

## Shared options

Python takes positional `data` and `imprint`, then keyword-only options. JavaScript takes one object and optionally accepts `onProgress`. The [shared cases](test-vectors/cases.json) work with `generate(**case)` or `await generate(options)`.

| Python | JavaScript | Meaning and default |
|---|---|---|
| data | data | Required nonblank payload string |
| imprint | imprint | String, list of lines or structured text imprint. Omit for an ordinary QR |
| colors | colors | #RGB, #RRGGBB or RGB triplet. One color for all lines or one per line. Defaults to black |
| background | background | block (default), lines or outline |
| min_version | minVersion | Smallest allowed version, default 1 |
| max_version | maxVersion | Largest allowed version, default 40 |
| min_error_correction | minErrorCorrection | L (default), M, Q or H |
| encoding | encoding | byte (default) starts with one UTF-8 segment with ECI 26 for non-ASCII data. auto allows encoder-specific segmentation |

Supply styling alongside a string or list, or inside the structured imprint. Mixing both forms is an error. When changing the number of lines in a saved design, supply matching colors. Both generate functions accept `scale` and `border`. Scale defaults to 16 pixels per module and border to four modules. Use positive integer scales and borders of at least four. The export limit is 8192 pixels per side.

Results include version, mask, error correction, module count, validation attempts and algorithm version. Python exposes an immutable RGB matrix and JavaScript returns a copy of the flat RGBA pixels. Diagnostics expose `weakest_margin` / `weakestMargin` and `damaged_codewords` / `damagedCodewords`. The nominal margin uses cutoff 128. See `minimum_reserve` / `minimumReserve` for the worst of all three cutoffs, `alignment_changes` / `alignmentChanges` for changed alignment modules at 128, and `encoding_recovered` / `encodingRecovered` for fallback use. Ordinary symbols have null margins.

For screens, `recommended_pixels` / `recommendedPixels` gives the width at four pixels per module and `preferred_pixels` / `preferredPixels` gives six. Both include the border. Use `pixels_per_module(width, height)` / `pixelsPerModule(width, height)` to check a square fitted into a pixel rectangle. Test the final placement at the intended distance.

Search stops at the first verified candidate in ranked order. PNG and SVG size overrides can fail verification. Regenerate with the new scale and border to search for another mask.

### Selection and editable files

Selection 0.8 prioritizes the weakest correction block, then fewer damaged codewords, then stream order for fallback ties, then the lowest mask number. Both libraries write and read [editable design format 1](specification/design.md). The format describes how to store settings. The algorithm version records how the QR grid was selected.

The [internal bitmap format](specification/bitmap.md) is versioned independently of Tiny5. See [JSON, PCF and binary benchmarks](experiments/bitmap-formats.md).
