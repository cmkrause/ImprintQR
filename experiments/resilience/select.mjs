// Instrument a temporary build. Keep the production selection and tie breaks intact.
import { build } from "esbuild";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
const out = "build/3e/";
const source = readFileSync("javascript/src/index.ts", "utf8");
const hook = "if (!valid.length) continue;";
assert.equal(source.split(hook).length, 2);
await build({
  stdin: {
    loader: "ts",
    resolveDir: resolve("javascript/src"),
    contents: source.replace(hook, hook + " globalThis.viable=valid;"),
  },
  bundle: true,
  format: "esm",
  outfile: out + "probe.mjs",
});
const { generate } = await import(pathToFileURL(resolve(out + "probe.mjs")));
const cases = readFileSync("experiments/resilience/development.jsonl", "utf8")
  .trim()
  .split("\n")
  .map(JSON.parse);
for (const { id, kind, group, ...options } of cases) {
  const q = await generate(options);
  const masks = globalThis.viable.map((m) => m.mask);
  assert(masks.includes(q.mask));
  writeFileSync(
    out + "js" + id + ".json",
    JSON.stringify({
      v: q.version,
      ec: q.errorCorrection,
      masks,
      winner: q.mask,
      pixels: Buffer.from(q.pixels).toString("base64"),
    }),
  );
}
