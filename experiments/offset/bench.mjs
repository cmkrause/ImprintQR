// Instrument an in-memory copy. Production sources stay untouched.
import fs from "node:fs";
import { build } from "esbuild";
import QR from "qrcode";
const src = fs
  .readFileSync("javascript/src/index.ts", "utf8")
  .replace(
    "overlay: TextOverlay): Uint8ClampedArray",
    "overlay: TextOverlay, dx=0, dy=0): Uint8ClampedArray",
  )
  .replace(
    "((y0 + y) * size + x0 + x)",
    "((y0 + dy + y) * size + x0 + dx + x)",
  );
await build({
  stdin: {
    contents:
      src +
      "\nexport {loadTiny5,textBitmap,makeOverlay,normalize,overlayMatrix,damage};",
    resolveDir: "javascript/src",
    loader: "ts",
  },
  outfile: "build/offset.mjs",
  platform: "node",
  format: "esm",
  bundle: true,
  packages: "external",
});
const { loadTiny5, textBitmap, makeOverlay, normalize, overlayMatrix, damage } =
  await import("../../build/offset.mjs");
const font = await loadTiny5();
const cases = fs
  .readFileSync("experiments/resilience/holdout.jsonl", "utf8")
  .trim()
  .split("\n")
  .map(JSON.parse);
const rows = fs
  .readFileSync("experiments/validation/outcomes.csv", "utf8")
  .trim()
  .split("\n")
  .map((x) => x.split(","))
  .filter((r) => r[1] == "py" && r[2] == "resilient");
const positions = [];
for (let x = -3; x <= 3; x++)
  for (let y = -3; y <= 3; y++) if (x * x + y * y <= 9) positions.push([x, y]);
positions.sort(([x, y], [a, b]) => x * x + y * y - a * a - b * b);
const results = ["id,policy,ms"];
for (const [id, , , , , v, ec] of rows) {
  const c = cases[id],
    { text, colors, background } = normalize(c),
    lines = text.map((text, i) => ({ text, color: colors[i] }));
  const ov = makeOverlay(
    text.map((t) => textBitmap(t, font)),
    lines,
    background,
  );
  const n = 17 + 4 * v;
  const plans = { center: [[0, 0]] };
  for (let r = 1; r <= 3; r++)
    for (let kind of ["axis", "disk"])
      plans[kind + r] = positions.filter(
        ([x, y]) => x * x + y * y <= r * r && (kind == "disk" || !x || !y),
      );
  for (const [key, plan] of Object.entries(plans)) {
    const times = [];
    for (let rep = 0; rep < 3; rep++) {
      const start = performance.now();
      const masks = Array.from({ length: 8 }, (_, maskPattern) =>
        QR.create([{ mode: "byte", data: new TextEncoder().encode(c.data) }], {
          version: +v,
          errorCorrectionLevel: ec,
          maskPattern,
        }),
      );
      for (const [x, y] of plan) {
        const left = Math.floor((n - ov.width) / 2) + x,
          top = Math.floor((n - ov.height) / 2) + y;
        if (Math.min(left, top, n - left - ov.width, n - top - ov.height) < 0)
          continue;
        for (const qr of masks) damage(qr, overlayMatrix(qr, ov, x, y));
      }
      times.push(performance.now() - start);
    }
    results.push(
      [id, key, times.sort((a, b) => a - b)[1].toFixed(3)].join(","),
    );
  }
}
fs.writeFileSync("experiments/offset/js.csv", results.join("\n") + "\n");
