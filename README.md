# ImprintQR

Create QR codes with lettering people can read before they scan. For example, a code can display **MENU** while a phone reads a restaurant URL. The text is part of the rendered image and can differ from the encoded data.

**Development preview.** Install locally from this repository. Registry releases and a hosted Studio are pending. Test your finished design at its intended size on real devices.

## Python

From the repository root, run `python -m pip install ./python` in a virtual environment (Python 3.10+).

```python
from imprintqr import generate

qr = generate("https://example.com", "#0054a4", "MENU", text_background="outline")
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
  const qr = await ImprintQR.generate("https://example.com",
    [{ text: "MENU", color: "#0054a4" }], "outline");
  ImprintQR.drawResult(document.querySelector("#code"), qr);
</script>
```

Studio imports the local workspace package. The build embeds the same Tiny5 bitmap used by Python. Generated files stay out of Git. To deploy, select GitHub Actions as the Pages source and manually run **Deploy Studio** on main.

## Development

- [Specification](specification/algorithm.md) covers layout, candidate search and validation.
- [Audit](specification/audit.md) explains why outputs can differ.
- [Shared cases](test-vectors/cases.json) drive both test suites. After installation and build, run `npm test` and `python -m unittest discover -s python/tests`.
- [Python](python/src/imprintqr), [TypeScript](javascript/src) and [Studio](website) contain the implementations.

Inspired by [Aaron Parecki’s Vanity-QRCODE project](https://aaronparecki.com/2015/10/05/12/fun-with-qr-codes). [Tiny5](https://github.com/Gissio/font_Tiny5) is bundled under the [SIL Open Font License](python/src/imprintqr/Tiny5-OFL.txt). Project licensing and third-party distribution review are pending.

See the [expanded benchmark](experiments/sweep.md) and [next steps](NEXT_STEPS.md).

For optional shared UTF-8 byte encoding, see the [encoding policy](specification/algorithm.md#encoding-policy) and [attendance validation](experiments/phase1.md).

## Choosing a profile

Fast takes the first cleanly decoded mask. Resilient compares clean masks under simulated blur, rotation and reduced resolution. Both prioritize compact size and then correction level. Python defaults to resilient. JavaScript and Studio default to fast. Enable **Resilient mode** in Studio before generating to compare masks.

- Python example — `generate("https://example.com", "#0054a4", "MENU", profile="fast")`
- JavaScript example — `await generate("https://example.com", [{text:"MENU",color:"#0054a4"}], "box", undefined, "auto", "resilient")`

The engines use different decoders and image filters. The same settings can produce different masks. Test physical output before distributing it.
