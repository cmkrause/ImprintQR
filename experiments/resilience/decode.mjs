import jsQR from "jsqr";
import { createInterface } from "node:readline";
for await (const line of createInterface({ input: process.stdin })) {
  const [expected, ...images] = JSON.parse(line);
  console.log(
    images
      .map((s) => {
        const pixels = new Uint8ClampedArray(Buffer.from(s, "base64"));
        const n = Math.sqrt(pixels.length / 4);
        const q = jsQR(pixels, n, n, { inversionAttempts: "dontInvert" });
        return !q ? "0" : q.data === expected ? "1" : "X";
      })
      .join(""),
  );
}
