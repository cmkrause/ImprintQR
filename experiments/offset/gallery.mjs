import fs from "node:fs";
import QR from "qrcode";
import pngjs from "pngjs";
import assert from "node:assert/strict";
import {
  loadTiny5,
  textBitmap,
  makeOverlay,
  normalize,
  overlayMatrix,
  damage,
} from "../../build/offset.mjs";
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
const picks = fs
  .readFileSync("experiments/offset/wide.csv", "utf8")
  .trim()
  .split("\n")
  .map((x) => x.split(","))
  .filter((r) => r[1] == "axis2");
let svg =
  '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="2030" viewBox="0 0 960 2030"><rect width="960" height="2030" fill="#eef2f5"/><g font-family="sans-serif" fill="#162f46" text-anchor="middle">';
let y = 0;
for (const [id, , , , mask, x, z] of picks) {
  const c = cases[id],
    { text, colors, background } = normalize(c),
    lines = text.map((text, i) => ({ text, color: colors[i] }));
  const ov = makeOverlay(
    text.map((t) => textBitmap(t, font)),
    lines,
    background,
  );
  const [, , , , , v, ec, old] = rows.find((r) => r[0] === id);
  const n = 17 + 4 * v;
  function render(m, dx, dy) {
    const qr = QR.create(
      [{ mode: "byte", data: new TextEncoder().encode(c.data) }],
      { version: +v, errorCorrectionLevel: ec, maskPattern: +m },
    );
    const pixels = overlayMatrix(qr, ov, dx, dy);
    assert(damage(qr, pixels).weakestMargin >= 1);
    return Buffer.from(pixels);
  }
  const a = render(old, 0, 0),
    b = render(mask, +x, +z);
  const path = "build/hold/py-resilient-" + id + ".rgba";
  if (fs.existsSync(path)) assert(a.equals(fs.readFileSync(path)));
  for (let i = 0; i < ov.width * ov.height; i++)
    if (ov.foreground[i] || ov.whiteArea[i]) {
      const p =
        4 *
        ((Math.floor((n - ov.height) / 2) + Math.floor(i / ov.width)) * n +
          Math.floor((n - ov.width) / 2) +
          (i % ov.width));
      const q = p + 4 * (+x + n * z);
      assert(a.subarray(p, p + 4).equals(b.subarray(q, q + 4)));
    }
  if (!+x && !+z) continue;
  const direction = +x ? "1 left" : +z < 0 ? "1 up" : "2 down";
  svg +=
    '<text x="480" y="' +
    (y + 32) +
    '" font-size="22" font-weight="bold">Case ' +
    id +
    " · " +
    text.join(" / ") +
    "</text>";
  for (const [col, buf] of [a, b].entries()) {
    const side = (n + 8) * Math.floor(430 / (n + 8)),
      s = side / (n + 8);
    const im = new pngjs.PNG({ width: side, height: side });
    im.data.fill(255);
    for (let j = 0; j < n * s; j++)
      for (let k = 0; k < n * s; k++) {
        const src = 4 * (Math.floor(j / s) * n + Math.floor(k / s));
        buf.copy(im.data, 4 * ((4 * s + j) * side + 4 * s + k), src, src + 4);
      }
    const cx = 240 + 480 * col;
    svg +=
      '<text x="' +
      cx +
      '" y="' +
      (y + 61) +
      '" font-size="18">' +
      (col ? direction + " · mask " + mask : "Centered · mask " + old) +
      '</text><image x="' +
      (cx - side / 2) +
      '" y="' +
      (y + 70 + Math.floor((430 - side) / 2)) +
      '" width="' +
      side +
      '" height="' +
      side +
      '" xlink:href="data:image/png;base64,' +
      pngjs.PNG.sync.write(im).toString("base64") +
      '"/>\n';
  }
  y += 505;
}
assert.equal(y, 2020);
fs.writeFileSync("experiments/offset/comparison.svg", svg + "</g></svg>\n");
