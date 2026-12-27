import { build } from "esbuild";
import fs from "node:fs";
import assert from "node:assert/strict";
const source = fs.readFileSync(
  "node_modules/qrcode/lib/core/qrcode.js",
  "utf8",
);
const anchor = "const buffer = new BitBuffer()";
assert.equal(source.split(anchor).length, 2);
assert(source.includes("// Add a terminator."));
const contents = source
  .replace(anchor, anchor + "; buffer.put(7,4); buffer.put(26,8)")
  .replace(
    "// Add a terminator.",
    "if(buffer.getLengthInBits()>dataTotalCodewordsBits)throw new RangeError('ECI capacity');",
  );
await build({
  stdin: { contents, resolveDir: "node_modules/qrcode/lib/core" },
  bundle: true,
  platform: "node",
  outfile: "build/eci.cjs",
});
const layout =
  fs.readFileSync("javascript/src/index.ts", "utf8") +
  "\nexport {loadTiny5,normalize,makeOverlay,textBitmap,overlayMatrix,damage,decoderImage,reads};";
await build({
  stdin: { contents: layout, loader: "ts", resolveDir: "javascript/src" },
  bundle: true,
  packages: "external",
  platform: "node",
  format: "esm",
  outfile: "build/layout.mjs",
});
await build({
  entryPoints: ["experiments/centered/prototype.ts"],
  format: "esm",
  platform: "node",
  outfile: "build/centered.mjs",
});
