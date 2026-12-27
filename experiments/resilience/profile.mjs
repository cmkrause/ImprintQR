// Evaluate the production JavaScript stresses independently of the test images.
import {readFileSync} from "node:fs";
import {createInterface} from "node:readline";
import {transformSync} from "esbuild";
import jsQR from "jsqr";
import {profiles, sample} from "../../javascript/src/ranking.ts";
const source = readFileSync("javascript/src/index.ts", "utf8");
const decoder = source.match(/function decoderImage\([\s\S]*?\n\}/)[0];
const {decoderImage} = await import("data:text/javascript," + encodeURIComponent(
  transformSync("export " + decoder, {loader:"ts"}).code));
for await (const line of createInterface({input:process.stdin})) {
  const [expected,n,rgba] = JSON.parse(line);
  const pixels = new Uint8ClampedArray(Buffer.from(rgba,"base64"));
  let score = 0;
  for (const [i,[scale,sigma,angle]] of profiles.entries()) {
    const image = decoderImage(pixels,n,scale);
    const data = sample(image.data,image.width,sigma,angle);
    if (jsQR(data,image.width,image.height,{inversionAttempts:"dontInvert"})?.data === expected)
      score += i+1;
  }
  console.log(score);
}
