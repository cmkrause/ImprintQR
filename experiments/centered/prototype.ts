import level from "qrcode/lib/core/error-correction-level.js";
import { createInterface } from "node:readline";
import plain from "qrcode";
import marked from "./eci.cjs";
import {
  loadTiny5,
  normalize,
  makeOverlay,
  textBitmap,
  overlayMatrix,
  damage,
  decoderImage,
  reads,
} from "./layout.mjs";
const font = await loadTiny5();
for await (const line of createInterface({ input: process.stdin })) {
  const { c, v, ec, m, eci, scales } = JSON.parse(line);
  const data = new TextEncoder().encode(c.data);
  const useEci = eci && data.some((byte) => byte > 127);
  const qr = (useEci ? marked : plain).create([{ data, mode: "byte" }], {
    version: v,
    errorCorrectionLevel: ec,
    maskPattern: m,
  });
  const { text, colors, background } = normalize(c);
  const lines = text.map((text: string, i: number) => ({
    text,
    color: colors[i],
  }));
  const ov = makeOverlay(
    text.map((t: string) => textBitmap(t, font)),
    lines,
    background,
  );
  const pixels = overlayMatrix(qr, ov);
  const metrics = damage({ ...qr, errorCorrectionLevel: level[ec] }, pixels);
  const exact = scales.map((s: number) =>
    reads(decoderImage(pixels, qr.modules.size, s, 4), c.data),
  );
  console.log(
    JSON.stringify([
      metrics.weakestMargin,
      metrics.damagedCodewords,
      Buffer.from(pixels).toString("base64"),
      exact,
    ]),
  );
}
