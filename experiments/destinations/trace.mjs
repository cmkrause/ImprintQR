// Only run against synthetic fixtures. Input is one JSON record per line.
import { createInterface } from "node:readline";
import { Decoder, Detector, grayscale, binarize } from "@nuintun/qrcode";
import Reader from "qrcode-reader";
const output = console.log;
console.log = () => {};
function decodeNu(im, utf8) {
  const it = new Detector().detect(
    binarize(grayscale(im), im.width, im.height),
  );
  const decoder = new Decoder(
    utf8
      ? {
          decode: (bytes) =>
            new TextDecoder("utf-8", { fatal: true }).decode(bytes),
        }
      : {},
  );
  for (let s = it.next(); !s.done; s = it.next(false)) {
    try {
      return decoder.decode(s.value.matrix).content;
    } catch {}
  }
}
for await (const line of createInterface({ input: process.stdin })) {
  const [name, d, rgba] = JSON.parse(line);
  const data = new Uint8ClampedArray(Buffer.from(rgba, "base64")),
    width = Math.sqrt(data.length / 4),
    im = { data, width, height: width };
  let value, forced;
  if (name === "reader") {
    const reader = new Reader();
    reader.callback = (err, out) => {
      if (!err) value = out?.result;
    };
    reader.decode(im);
  } else {
    value = decodeNu(im, false);
    forced = decodeNu(im, true) === d;
  }
  const pos = Array.from(
    { length: Math.max(d.length, value?.length ?? 0) },
    (_, i) => i,
  ).filter((i) => d[i] !== value?.[i]);
  output(
    JSON.stringify([
      value == null ? "missing" : value === d ? "exact" : "different",
      value?.length,
      pos.length,
      pos[0],
      value?.slice(pos[0], pos[0] + 10),
      forced,
    ]),
  );
}
