import assert from "node:assert/strict";
import { generate, load } from "imprintqr";
import { readFileSync, writeFileSync } from "node:fs";
const quick = { profile: "fast" };
for (const [version, level, limit] of [
  [1, "H", 7],
  [1, "L", 17],
  [40, "H", 1273],
  [40, "L", 2953],
]) {
  const opts = { ...quick, minVersion: version, maxVersion: version, minErrorCorrection: level };
  const q = await generate({ ...opts, data: "a".repeat(limit) });
  assert.equal(q.version, version);
  assert.equal(q.errorCorrection, level);
  await assert.rejects(generate({ ...opts, data: "a".repeat(limit + 1) }), { code: "CAPACITY_EXCEEDED" });
}
for (const data of ["é", "e\u0301", "汉字", "🌎", "a\0b", "a\r\nb", "  data  "]) {
  const q = await generate({ data, ...quick });
  assert.equal((await load(await q.toPNG())).data, data);
}
for (const [extra, code] of [
  [{ data: "\ud800" }, "INVALID_OPTION"],
  [{ maxVersion: 0 }, "CONSTRAINT"],
  [{ imprint: "🌎" }, "UNSUPPORTED_GLYPH"],
  [{ unknown: 1 }, "INVALID_OPTION"],
  [{ imprint: "X", colors: [255, 0, 300] }, "INVALID_IMPRINT"],
  [{ onProgress: true }, "INVALID_OPTION"],
])
  await assert.rejects(generate({ data: "x", ...extra }), { code });
for (const ext of ["png", "svg"]) {
  const q = await load(readFileSync("py." + ext));
  assert.equal(q.data, "New 🌎");
  const next = await q.regenerate({ data: "Edited 東京" });
  writeFileSync("node." + ext, ext === "png" ? await next.toPNG() : next.toSVG());
}
console.log("Installed JS boundary checks passed");
