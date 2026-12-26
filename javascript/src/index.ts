import { penalty, profiles, sample } from "./ranking";
export type Profile = "fast" | "resilient";
import type QRCodeTypes from "qrcode";

export type BackgroundMode = "box" | "boxes" | "outline";
interface TextLine { text: string; color: string }
export interface GenerationProgress { version: number; errorCorrection: string; attempts: number }
export interface QRResult {
  pixels: Uint8ClampedArray;
  moduleCount: number;
  version: number;
  errorCorrection: string;
  mask: number;
  attempts: number;
}
interface Glyph { width: number; height: number; xOffset: number; yOffset: number; advance: number; rows: boolean[][] }
interface Bitmap { width: number; height: number; data: Uint8Array }
interface TextOverlay { width: number; height: number; foreground: Uint8Array; whiteArea: Uint8Array; colors: Uint8Array }

const ERROR_LEVELS = ["H", "Q", "M", "L"] as const;
let fontPromise: Promise<Map<string, Glyph>> | null = null;

function parseBdf(source: string): Map<string, Glyph> {
  const glyphs = new Map<string, Glyph>();
  let encoding = -1, advance = 0, box = [0, 0, 0, 0], bitmapRows: string[] = [];
  let readingBitmap = false;
  for (const rawLine of source.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (line.startsWith("STARTCHAR ")) {
      encoding = -1; advance = 0; box = [0, 0, 0, 0]; bitmapRows = []; readingBitmap = false;
    } else if (line.startsWith("ENCODING ")) encoding = Number(line.split(/\s+/)[1]);
    else if (line.startsWith("DWIDTH ")) advance = Number(line.split(/\s+/)[1]);
    else if (line.startsWith("BBX ")) box = line.split(/\s+/).slice(1, 5).map(Number);
    else if (line === "BITMAP") readingBitmap = true;
    else if (line === "ENDCHAR") {
      const [width, height, xOffset, yOffset] = box;
      const rows = bitmapRows.map((hex) => {
        const bitCount = hex.length * 4;
        const value = BigInt(`0x${hex || "0"}`);
        return Array.from({ length: width }, (_, x) => Boolean(value & (1n << BigInt(bitCount - 1 - x))));
      });
      if (encoding >= 0) glyphs.set(String.fromCodePoint(encoding), { width, height, xOffset, yOffset, advance, rows });
      readingBitmap = false;
    } else if (readingBitmap && line) bitmapRows.push(line);
  }
  return glyphs;
}

import fontSource from "./font";
function loadTiny5() {
  return fontPromise ??= Promise.resolve(parseBdf(fontSource));
}

function textBitmap(text: string, font: Map<string, Glyph>): Bitmap {
  const positioned: Array<{ glyph: Glyph; penX: number }> = [];
  const unsupported: string[] = [];
  let penX = 0;
  for (const character of Array.from(text)) {
    const glyph = font.get(character);
    if (!glyph) { unsupported.push(`U+${character.codePointAt(0)!.toString(16).toUpperCase().padStart(4, "0")}`); continue; }
    if (glyph.width && glyph.height) positioned.push({ glyph, penX });
    penX += glyph.advance;
  }
  if (unsupported.length) throw new Error(`Tiny5 does not contain: ${unsupported.join(", ")}`);
  if (!positioned.length) throw new Error("Each line needs at least one visible character.");
  const minX = Math.min(...positioned.map(({ glyph, penX: x }) => x + glyph.xOffset));
  const maxX = Math.max(...positioned.map(({ glyph, penX: x }) => x + glyph.xOffset + glyph.width));
  const minY = Math.min(...positioned.map(({ glyph }) => glyph.yOffset));
  const maxY = Math.max(...positioned.map(({ glyph }) => glyph.yOffset + glyph.height));
  const width = maxX - minX, height = maxY - minY;
  const data = new Uint8Array(width * height);
  for (const { glyph, penX: x } of positioned) {
    const x0 = x + glyph.xOffset - minX;
    const y0 = maxY - (glyph.yOffset + glyph.height);
    glyph.rows.forEach((row, y) => row.forEach((set, xx) => { if (set) data[(y0 + y) * width + x0 + xx] = 1; }));
  }
  return { width, height, data };
}

function parseColor(color: string): [number, number, number] {
  const match = /^#([0-9a-f]{6})$/i.exec(color.trim());
  if (!match) throw new Error(`Invalid color: ${color}`);
  return [0, 2, 4].map((offset) => Number.parseInt(match[1].slice(offset, offset + 2), 16)) as [number, number, number];
}

function dilate(source: Uint8Array, width: number, height: number): Uint8Array {
  const result = new Uint8Array(source.length);
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    if (!source[y * width + x]) continue;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const xx = x + dx, yy = y + dy;
      if (xx >= 0 && xx < width && yy >= 0 && yy < height) result[yy * width + xx] = 1;
    }
  }
  return result;
}

function makeOverlay(bitmaps: Bitmap[], lines: TextLine[], mode: BackgroundMode): TextOverlay {
  const textWidth = Math.max(...bitmaps.map((bitmap) => bitmap.width));
  const textHeight = bitmaps.reduce((sum, bitmap) => sum + bitmap.height, 0) + bitmaps.length - 1;
  const width = textWidth + 2, height = textHeight + 2;
  const foreground = new Uint8Array(width * height), colors = new Uint8Array(width * height * 3);
  const bounds: Array<{ x: number; y: number; bitmap: Bitmap }> = [];
  let lineY = 1;
  bitmaps.forEach((bitmap, index) => {
    const lineX = 1 + Math.floor((textWidth - bitmap.width) / 2);
    const rgb = parseColor(lines[index].color);
    bounds.push({ x: lineX, y: lineY, bitmap });
    for (let y = 0; y < bitmap.height; y++) for (let x = 0; x < bitmap.width; x++) {
      if (!bitmap.data[y * bitmap.width + x]) continue;
      const target = (lineY + y) * width + lineX + x;
      foreground[target] = 1;
      colors[target * 3] = rgb[0]; colors[target * 3 + 1] = rgb[1]; colors[target * 3 + 2] = rgb[2];
    }
    lineY += bitmap.height + 1;
  });
  let whiteArea = new Uint8Array(width * height);
  if (mode === "box") whiteArea.fill(1);
  else if (mode === "boxes") {
    for (const { x, y, bitmap } of bounds) for (let yy = y - 1; yy <= y + bitmap.height; yy++) for (let xx = x - 1; xx <= x + bitmap.width; xx++) whiteArea[yy * width + xx] = 1;
  } else {
    const silhouette = new Uint8Array(width * height);
    for (const { x: lineX, y: lineY, bitmap } of bounds) for (let y = 0; y < bitmap.height; y++) {
      let left = bitmap.width, right = -1;
      for (let x = 0; x < bitmap.width; x++) if (bitmap.data[y * bitmap.width + x]) { left = Math.min(left, x); right = Math.max(right, x); }
      if (right >= 0) for (let x = left; x <= right; x++) silhouette[(lineY + y) * width + lineX + x] = 1;
    }
    whiteArea.set(dilate(silhouette, width, height));
  }
  return { width, height, foreground, whiteArea, colors };
}

function overlayMatrix(qr: QRCodeTypes.QRCode, overlay: TextOverlay): Uint8ClampedArray | null {
  const size = qr.modules.size;
  if (overlay.width > size || overlay.height > size) return null;
  const pixels = new Uint8ClampedArray(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const index = (y * size + x) * 4, value = qr.modules.get(y, x) ? 0 : 255;
    pixels[index] = value; pixels[index + 1] = value; pixels[index + 2] = value; pixels[index + 3] = 255;
  }
  const x0 = Math.floor((size - overlay.width) / 2), y0 = Math.floor((size - overlay.height) / 2);
  for (let y = 0; y < overlay.height; y++) for (let x = 0; x < overlay.width; x++) {
    const oi = y * overlay.width + x, destination = ((y0 + y) * size + x0 + x) * 4;
    if (overlay.whiteArea[oi]) pixels[destination] = pixels[destination + 1] = pixels[destination + 2] = 255;
    if (overlay.foreground[oi]) {
      pixels[destination] = overlay.colors[oi * 3]; pixels[destination + 1] = overlay.colors[oi * 3 + 1]; pixels[destination + 2] = overlay.colors[oi * 3 + 2];
    }
  }
  return pixels;
}

function decoderImage(modulePixels: Uint8ClampedArray, moduleCount: number, scale = 4, border = 4) {
  const dimension = (moduleCount + border * 2) * scale;
  const output = new Uint8ClampedArray(dimension * dimension * 4); output.fill(255);
  for (let my = 0; my < moduleCount; my++) for (let mx = 0; mx < moduleCount; mx++) {
    const source = (my * moduleCount + mx) * 4;
    for (let dy = 0; dy < scale; dy++) for (let dx = 0; dx < scale; dx++) {
      const x = (mx + border) * scale + dx, y = (my + border) * scale + dy, target = (y * dimension + x) * 4;
      output[target] = modulePixels[source]; output[target + 1] = modulePixels[source + 1]; output[target + 2] = modulePixels[source + 2]; output[target + 3] = 255;
    }
  }
  return { data: output, width: dimension, height: dimension };
}

const nextFrame = () => new Promise<void>((resolve) => setTimeout(resolve, 0));

export interface GenerateOptions {
  data: string;
  text: string | string[];
  colors?: string | string[];
  background?: BackgroundMode;
  encoding?: "auto" | "byte";
  profile?: Profile;
  onProgress?: (progress: GenerationProgress) => void;
}

export async function generate({
  data: payloadText, text, colors = "#000000", background: mode = "box",
  encoding = "byte", profile = "resilient", onProgress,
}: GenerateOptions): Promise<QRResult> {
  const labels = Array.isArray(text) ? text : [text];
  if (Array.isArray(colors) && colors.length !== labels.length)
    throw new Error("Supply one color per text line");
  const lines = labels.map((text, i) => ({ text, color: Array.isArray(colors) ? colors[i] : colors }));
  if (profile !== "fast" && profile !== "resilient") throw new Error("Invalid profile");
  if (!["box","boxes","outline"].includes(mode)) throw new Error("Invalid background mode");
  if (!payloadText.trim()) throw new Error("Enter data to encode.");
  if (!lines.length || lines.some((line) => !line.text.trim())) throw new Error("Every text line must contain a visible character.");
  const [font, { default: QRCode }, { default: jsQR }] = await Promise.all([
    loadTiny5(),
    import("qrcode"),
    import("jsqr"),
  ]);
  if (encoding !== "auto" && encoding !== "byte") throw new Error("Invalid encoding");
  const payload: string | QRCodeTypes.QRCodeSegment[] = encoding === "byte"
    ? [{ mode: "byte", data: new TextEncoder().encode(payloadText) }] : payloadText;
  const overlay = makeOverlay(lines.map((line) => textBitmap(line.text, font)), lines, mode);
  if (overlay.width > 177 || overlay.height > 177) throw new Error("The text is larger than a Version 40 QR code can contain.");
  let attempts = 0;
  const minimumVersion = Math.max(1, Math.ceil((Math.max(overlay.width, overlay.height) - 17) / 4));
  for (let version = minimumVersion; version <= 40; version++) for (const errorCorrection of ERROR_LEVELS) {
    const valid: QRResult[] = [];
    for (let mask = 0; mask < 8; mask++) {
      let qr: QRCodeTypes.QRCode;
      try { qr = QRCode.create(payload, { version, errorCorrectionLevel: errorCorrection, maskPattern: mask as QRCodeTypes.QRCodeMaskPattern }); }
      catch (error) {
        if (error instanceof Error && /(code length overflow|cannot contain this amount of data|minimum version required)/i.test(error.message)) break;
        throw error;
      }
      const pixels = overlayMatrix(qr, overlay); if (!pixels) continue;
      attempts++; onProgress?.({ version, errorCorrection, attempts });
      const validation = decoderImage(pixels, qr.modules.size);
      const decoded = jsQR(validation.data, validation.width, validation.height, { inversionAttempts: "dontInvert" });
      if (decoded?.data === payloadText) {
        const result = { pixels, moduleCount: qr.modules.size, version, errorCorrection, mask, attempts };
        if (profile === "fast") return result;
        valid.push(result);
      }
      if (attempts % 4 === 0) await nextFrame();
    }
    if (!valid.length) continue;
    if (valid.length === 1) return {...valid[0], attempts};
    // Earlier candidates win tied scores, so an upper bound equal to best can stop.
    const ordered = valid.map(q=>({q, cost:penalty(q.pixels,q.moduleCount)}))
      .sort((a,b)=>a.cost-b.cost || a.q.mask-b.q.mask);
    let best = -1, winner = ordered[0].q;
    for (const {q} of ordered) {
      let score = 0;
      for (let i=profiles.length-1; i>=0; i--) {
        if (score+(i+1)*(i+2)/2 <= best) break;
        const [scale, sigma, angle] = profiles[i];
        const image = decoderImage(q.pixels,q.moduleCount,scale);
        const data = sample(image.data,image.width,sigma,angle);
        if (jsQR(data,image.width,image.height,{inversionAttempts:"dontInvert"})?.data===payloadText)
          score += i+1;
        await nextFrame();
      }
      if (score>best) { best=score; winner=q; }
      if (best===21) break;
    }
    return {...winner, attempts};
  }
  throw new Error("No candidate through Version 40 decoded successfully. Try fewer or shorter lines, a darker color, or a tighter background mode.");
}

export function drawResult(canvas: HTMLCanvasElement, result: QRResult, scale = 16, border = 4) {
  if (!Number.isInteger(scale) || scale < 1 || !Number.isInteger(border) || border < 4) throw new Error("Invalid scale or border");
  const image = decoderImage(result.pixels, result.moduleCount, scale, border);
  canvas.width = image.width; canvas.height = image.height;
  const context = canvas.getContext("2d"); if (!context) throw new Error("Canvas is unavailable.");
  context.putImageData(new ImageData(image.data, image.width, image.height), 0, 0);
}

// Browser Promise overloads. Keep the public declarations independent of @types/qrcode.
interface SizeOptions { scale?: number; margin?: number }
export type BrowserOptions = SizeOptions & (
  | Omit<GenerateOptions, "data">
  | {
      text?: undefined;
      width?: number;
      version?: number;
      maskPattern?: number;
      errorCorrectionLevel?: string;
      color?: { dark?: string; light?: string };
      type?: string;
      rendererOpts?: { quality?: number };
    }
);

type BrowserArgs =
  | [data: string, options?: BrowserOptions]
  | [canvas: HTMLCanvasElement, data: string, options?: BrowserOptions];

async function renderBrowser(format: "toCanvas" | "toDataURL", args: BrowserArgs) {
  const supplied = typeof args[0] !== "string";
  const canvas = supplied ? args[0] as HTMLCanvasElement : undefined;
  const data = supplied ? args[1] : args[0];
  const options = (supplied ? args[2] : args[1]) as BrowserOptions | undefined;
  if (typeof data !== "string" || (supplied && !canvas?.getContext) ||
      args.length > (supplied ? 3 : 2) || (options !== undefined && (!options || typeof options !== "object")))
    throw new TypeError("Expected optional canvas, string data and optional options. Use promises.");

  if (options?.text === undefined) {
    for (const key of ["colors", "background", "profile", "encoding", "onProgress"])
      if (options && key in options) throw new Error(key + " requires text");
    const qr = (await import("qrcode")).default;
    // The bundled browser renderer supports both overloads for either format.
    const render = qr[format] as (...args: BrowserArgs) => Promise<HTMLCanvasElement | string>;
    return render(...args);
  }

  const { scale = 16, margin = 4, ...generation } = options;
  for (const key of Object.keys(generation))
    if (!["text", "colors", "background", "encoding", "profile", "onProgress"].includes(key))
      throw new Error("Unsupported with lettering: " + key);
  const target = canvas ?? document.createElement("canvas");
  drawResult(target, await generate({ ...generation, data }), scale, margin);
  target.style.width = target.width + "px";
  target.style.height = target.height + "px";
  return format === "toCanvas" ? target : target.toDataURL("image/png");
}

export function toCanvas(...args: BrowserArgs): Promise<HTMLCanvasElement> {
  return renderBrowser("toCanvas", args) as Promise<HTMLCanvasElement>;
}

export function toDataURL(...args: BrowserArgs): Promise<string> {
  return renderBrowser("toDataURL", args) as Promise<string>;
}

export default { generate, drawResult, toCanvas, toDataURL };
