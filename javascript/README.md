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

Selection 0.8 preserves the original search and tries alternate segments for failed ASCII text designs with a version ceiling below 40 in byte mode. Default byte encoding labels non-ASCII text as UTF-8 using ECI 26. Editable PNG and SVG files use design format 1.

[Documentation and source](https://github.com/cmkrause/ImprintQR) · MIT code · See the bundled third-party notices for dependency and font licenses.
