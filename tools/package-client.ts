// This file runs outside the workspace against the actual npm tarball.
import QR, { generate, load, fontVersion, type QRResult, type GenerateOptions } from "imprintqr";

const options: GenerateOptions = {
  data: "https://example.com/café/東京",
  imprint: { type: "text", text: ["QR", "LAB"], colors: ["#05a", [30, 70, 120]], background: "lines" },
  profile: "fast",
  minVersion: 5,
  minErrorCorrection: "Q",
};
const result: QRResult = await generate(options);
const reopened = await load(await result.toPNG({ scale: 9, border: 5 }));
if (
  reopened.data !== options.data ||
  QR.fontVersion !== fontVersion ||
  reopened.imprint?.fontVersion !== fontVersion ||
  reopened.scale !== 9 ||
  reopened.border !== 5 ||
  reopened.minVersion !== 5 ||
  reopened.minErrorCorrection !== "Q" ||
  reopened.imprint.colors.join(",") !== "#0055aa,#1e4678" ||
  !result.toSVG().includes("<metadata") ||
  result.toSVG({ metadata: false }).includes("<metadata")
)
  throw Error("Installed TypeScript API or metadata mismatch");
console.log("Installed TypeScript and ESM exports passed");
