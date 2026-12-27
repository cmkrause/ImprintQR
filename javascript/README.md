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

Selection 0.6 uses one ranked search. Omit the retired `profile` option. Default byte encoding labels non-ASCII text as UTF-8 using ECI 26. Editable format 1 files reopen under the current algorithm and new exports use format 2.

[Documentation and source](https://github.com/cmkrause/ImprintQR) · MIT code · See the bundled third-party notices for dependency and font licenses.
