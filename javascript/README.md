# ImprintQR for JavaScript and TypeScript

Generate a QR with a human-readable imprint. Scanners recover the original data.

```js
import { generate, load } from "imprintqr";

const qr = await generate({data: "https://example.org", imprint: "MENU", colors: "#05a"});
const png = await qr.toPNG();
const restored = await load(png);
const svg = restored.toSVG({metadata: false});
```

Use the ES module or load the included standalone script `dist/imprintqr.min.js` to access the browser global `ImprintQR`. PNG export and import require CompressionStream and DecompressionStream respectively. The declarations use TypeScript 5.7+ typed arrays and DOM types.

Editable exports include the destination and styling by default. Inspect destinations before opening links. Test actual prints at their intended size.

## Constrained designs

[Selection 0.8](https://github.com/cmkrause/ImprintQR/blob/main/specification/algorithm.md) keeps successful 0.7 patterns. For a lettered ASCII destination in default byte mode, setting a maximum version below 40 allows a retry with alternate QR segments if the ordinary search fails. The example keeps correction level H and fits version 4.

```js
import { generate } from "imprintqr";

const qr = await generate({
  data: "https://example.org/menu/0", imprint: "2027", colors: "#1b4840",
  background: "outline", maxVersion: 4, minErrorCorrection: "H"
});
console.log(qr.diagnostics.encodingRecovered, qr.recommendedPixels); // true 164
```

The recovery flag tells you whether alternate segmentation was used. The suggested 164 px width includes the border at four pixels per module. Test the final placement. If no verified pattern fits, generation fails.

Default byte encoding labels non-ASCII text as UTF-8 using ECI 26. Editable PNG and SVG files still use design format 1.

[Documentation and source](https://github.com/cmkrause/ImprintQR) · MIT code · See the bundled third-party notices for dependency and font licenses.
