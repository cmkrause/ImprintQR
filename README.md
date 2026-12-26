# ImprintQR

Create QR codes with lettering people can read before they scan. For example, a code can display **MENU** while a phone reads a restaurant URL. The text is part of the rendered image and can differ from the encoded data.

**Development preview.** Install locally from this repository. Registry releases and a hosted Studio are pending. Test your finished design at its intended size on real devices.

## Python

From the repository root, run `python -m pip install ./python` in a virtual environment (Python 3.10+).

```python
from imprintqr import generate

qr = generate(data="https://example.com", text="MENU", colors="#0054a4", background="outline")
qr.save("menu.png")
print(qr.version, qr.error_correction, qr.mask)
```

For multiple lines, pass a list of strings and either one color or a matching list of colors. The default background is `box`.

## JavaScript and Studio

With Node 24, run `npm ci` followed by `npm run build` from the repository root. Serve the result with `python -m http.server 8000 --directory dist` and open http://localhost:8000/.

The build emits a typed ES module and a standalone browser script. Copy `javascript/dist/imprintqr.min.js` and the accompanying font license to your site. For example,

```html
<canvas id="code"></canvas>
<script src="./imprintqr.min.js"></script>
<script type="module">
  const qr = await ImprintQR.generate({
    data: "https://example.com", text: "MENU", colors: "#0054a4", background: "outline"
  });
  ImprintQR.drawResult(document.querySelector("#code"), qr);
</script>
```

Studio imports the local workspace package. The build embeds the same Tiny5 bitmap used by Python. Generated files stay out of Git. To deploy, select GitHub Actions as the Pages source and manually run **Deploy Studio** on main.

## Compatibility helpers

For common Python `qrcode.make` calls, change the import and keep the call. Add `text` to opt into lettering.

```python
import imprintqr as qrcode

qrcode.make("https://example.com").save("plain.png")
qrcode.make("https://example.com", text="MENU", colors="#0054a4",
            box_size=8, border=4).save("menu.png")
```

With omitted text or `text=None`, Python delegates to `qrcode.make` and returns its usual image wrapper. Lettered calls return a Pillow image, which supports `save()` directly. Use `generate()` for selection metadata.

For browser code using the Promise API, change the default import. Both functions also work as named exports or on the standalone `ImprintQR` global.

```javascript
import QRCode from "imprintqr";

const canvas = document.querySelector("#code");
await QRCode.toCanvas(canvas, "https://example.com");
const png = await QRCode.toDataURL("https://example.com", {
  text: "MENU", colors: "#0054a4", scale: 8, margin: 4
});
```

Both functions accept an optional canvas first, a string payload, then an optional options object. They resolve to the supplied or newly created canvas and an image data URL, respectively. Plain calls use the bundled qrcode browser renderer. Lettered data URLs are PNG. This subset excludes callbacks, segment arrays, Node server rendering and the Python QRCode class.

Lettered calls support `colors`, `background`, `profile` and `encoding`. JavaScript also supports `onProgress`. Use Python `box_size` and `border` or JavaScript `scale` and `margin` (integer defaults 16 and 4, minimums 1 and 4). Unsupported lettering options raise an exception or reject the Promise. These include fixed versions, correction levels, masks, exact image widths and custom module styling. Remove those constraints to allow automatic selection. Empty lettering is invalid.

## Development

- To run browser compatibility checks after building, install Playwright with `python -m pip install playwright`, run `python -m playwright install chromium`, then `python javascript/browser_test.py`.
- [Specification](specification/algorithm.md) covers layout, candidate search and validation.
- [Audit](specification/audit.md) explains why outputs can differ.
- [Shared cases](test-vectors/cases.json) drive both test suites. After installation and build, run `npm test` and `python -m unittest discover -s python/tests`.
- [Python](python/src/imprintqr), [TypeScript](javascript/src) and [Studio](website) contain the implementations.

Inspired by [Aaron Parecki’s Vanity-QRCODE project](https://aaronparecki.com/2015/10/05/12/fun-with-qr-codes). [Tiny5](https://github.com/Gissio/font_Tiny5) is bundled under the [SIL Open Font License](python/src/imprintqr/Tiny5-OFL.txt). Project licensing and third-party distribution review are pending.

See the [expanded benchmark](experiments/sweep.md) and [next steps](NEXT_STEPS.md).

## Shared options

Python accepts positional `data` and `text` followed by keyword-only options. JavaScript takes one options object and also accepts an optional `onProgress` callback. The [shared examples](test-vectors/cases.json) work directly with Python `generate(**case)` and JavaScript `await generate(options)`.

| Name | Meaning | Default |
| --- | --- | --- |
| data | Exact string the scanner should read | Required |
| text | Visible lettering, one string or a list of lines | Required |
| colors | One #RRGGBB value or one per line | #000000 |
| background | White area behind lettering, either box, boxes or outline | box |
| encoding | Single UTF-8 byte segment or encoder-specific auto segmentation | byte |
| profile | Resilient compares masks under simulated degradation. Fast takes the first clean decode. | resilient |

Studio explicitly selects fast for previews. Enable **Resilient mode** to compare masks. The engines use different decoders and image filters, so a winning mask or version can differ. Auto encoding can reduce size for numeric inputs. See the [encoding policy](specification/algorithm.md#encoding-policy) and [attendance validation](experiments/phase1.md).

Python `qr.render(scale=16, border=4)` and JavaScript `drawResult(canvas, qr, 16, 4)` use pixels per module and white border width in modules. The minimum border is four.

## Migrating preview code

Replace Python `url`, `font_color`, `text_background` and `box_size` with `data`, `colors`, `background` and `scale`. Move text to the second argument. Read normalized lines and RGB triples from `qr.text` and `qr.colors`. In JavaScript split each old line object into matching text and color arrays. For previous encoder behavior select `auto` explicitly and for the previous JavaScript search select `fast`. Earlier positional signatures are unsupported.
