// Test adapters, installed only in the experiment directory.
import { createInterface } from "node:readline";
import Z from "@zxing/library";
import { Decoder, Detector, grayscale, binarize } from "@nuintun/qrcode";
import qr from "qr/decode.js";
import Reader from "qrcode-reader";
import jsQR from "jsqr";
const log = console.log;
console.log = () => {};
function nu(image) {
  const it = new Detector().detect(binarize(grayscale(image), image.width, image.height));
  for (let step = it.next(); !step.done; step = it.next(false)) {
    try {
      return new Decoder().decode(step.value.matrix).content;
    } catch {}
  }
}
function legacy(image) {
  let value;
  const reader = new Reader();
  reader.callback = (err, out) => {
    if (!err) value = out?.result;
  };
  reader.decode(image);
  return value;
}
function zxing(im) {
  const rgb = new Int32Array(im.width * im.height);
  for (let i = 0; i < rgb.length; i++)
    rgb[i] = (im.data[i * 4] << 16) | (im.data[i * 4 + 1] << 8) | im.data[i * 4 + 2];
  const source = new Z.RGBLuminanceSource(rgb, im.width, im.height);
  return new Z.QRCodeReader().decode(new Z.BinaryBitmap(new Z.HybridBinarizer(source))).getText();
}
const readers = [
  (im) => jsQR(im.data, im.width, im.height, { inversionAttempts: "dontInvert" })?.data,
  zxing,
  nu,
  qr,
  legacy,
];
for await (const line of createInterface({ input: process.stdin })) {
  const [d, b64] = JSON.parse(line);
  const data = new Uint8ClampedArray(Buffer.from(b64, "base64"));
  const width = Math.sqrt(data.length / 4);
  const out = readers.map((fn) => {
    try {
      const s = fn({ width, height: width, data });
      if (process.env.TRACE_QR && s && s !== d) console.error(fn.name, JSON.stringify(s).slice(0, 100));
      return s == null || s === "" ? "0" : s === d ? "1" : "X";
    } catch {
      return "0";
    }
  });
  log(out.join(""));
}
