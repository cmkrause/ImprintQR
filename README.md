# ImprintQR

Create QR codes with lettering people can read before they scan. For example, a code can display **MENU** while a phone reads a restaurant URL. The text is part of the rendered image and can differ from the encoded data.

**Development preview.** Install locally from this repository. Registry releases and a hosted Studio are pending. Test your finished design at its intended size on real devices.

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

Studio imports the local workspace package. The build embeds the same Tiny5 bitmap used by Python. The checked-in compact font is verified against its [pinned source](assets/fonts/Tiny5/SOURCE.md) at build time. See the [font comparison](experiments/font-review.md). To deploy, select GitHub Actions as the Pages source and manually run **Deploy Studio** on main.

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

## Development

[Selection 0.6](specification/algorithm.md) reserves at least one correctable codeword per block for text designs. Each library verifies with its own decoder at several scales and rechecks PNG and SVG exports at the requested size. If a grid fails, recovery may add up to three versions within your limits. Each adds four modules per side. Keep the module size constant to preserve physical lettering size. Use a maximum version when space is limited. Generation fails explicitly if no verified candidate fits. [Development results](experiments/resilience/production.md) cover software checks only. Test real displays and prints before distribution.

- To run browser compatibility checks after building, install Playwright with `python -m pip install playwright`, run `python -m playwright install chromium`, then `python javascript/browser_test.py` and `python javascript/interop_test.py`.
- [Specification](specification/algorithm.md) covers layout, candidate search and validation.
- [Audit](specification/audit.md) explains why outputs can differ.
- [Shared cases](test-vectors/cases.json) drive both test suites. After installation and build, run `npm test` and `python -m unittest discover -s python/tests`.
- [Python](python/src/imprintqr), [TypeScript](javascript/src) and [Studio](website) contain the implementations.

Inspired by [Aaron Parecki’s Vanity-QRCODE project](https://aaronparecki.com/2015/10/05/12/fun-with-qr-codes). [Tiny5](https://github.com/Gissio/font_Tiny5) is bundled under the [SIL Open Font License](assets/fonts/Tiny5/OFL.txt). Original ImprintQR code is available under the [MIT License](LICENSE), copyright © 2026 Christopher Krause. Bundled components retain their [third-party licenses](THIRD_PARTY_NOTICES.md). Keep the notices with redistributed builds.

See the [expanded benchmark](experiments/sweep.md) and [next steps](NEXT_STEPS.md).

## Editable designs

In Studio, choose **Open editable PNG or SVG** to regenerate a design. Review the destination, edit it and generate again. To export a plain image, clear **Include editable design information**. Native exports include the destination and settings by default. Anyone with the file can read them. Image optimizers and screenshots can remove this information.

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
| encoding | encoding | byte (default) uses one UTF-8 segment with ECI 26 for non-ASCII data. auto allows encoder-specific segmentation |

Supply styling alongside a string or list, or inside the structured imprint. Mixing both forms is an error. When changing the number of lines in a saved design, supply matching colors. Both generate functions accept `scale` and `border`. Scale defaults to 16 pixels per module and border to four modules. Use positive integer scales and borders of at least four. The export limit is 8192 pixels per side.

Results include version, mask, error correction, module count, validation attempts and algorithm version. Python exposes an immutable RGB matrix and JavaScript returns a copy of the flat RGBA pixels. Diagnostics expose `weakest_margin` / `weakestMargin` and `damaged_codewords` / `damagedCodewords`. Ordinary symbols have a null margin. Search stops at the first verified candidate in ranked order, so the verified count is one and the old simulation score is null. PNG and SVG size overrides can fail verification. Regenerate with the new scale and border to search for another mask.

### Preview migration

Selection 0.6 uses a single ranked search in Studio and both libraries. Remove the `profile` option from calls. Each candidate must leave at least one spare correctable word per block for imprinted codes. The search prioritizes the weakest block, then fewer damaged words, then the lowest mask number. Editable format 2 drops the profile setting. Format 1 artwork still undergoes the same destination check before regenerating with the current algorithm.

Replace the old top-level `text` with `imprint`, `box` with `block` and `boxes` with `lines`. Read normalized text and colors through the result's imprint. Structured text objects keep the field `text`. Use hexadecimal or RGB colors instead of named colors. Both libraries now use native generation for unlettered designs when no imprint is supplied to `generate`.

The [internal bitmap format](specification/bitmap.md) is versioned independently of Tiny5. See [JSON, PCF and binary benchmarks](experiments/bitmap-formats.md).
