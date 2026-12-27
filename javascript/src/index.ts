import { png, svg, settings, dimensions, type RenderOptions } from "./design";
export type { RenderOptions } from "./design";
import { penalty, profiles, sample } from "./ranking";
export type Profile = "fast" | "resilient";
import type QRCodeTypes from "qrcode";

export type BackgroundMode = "block" | "lines" | "outline";
interface TextLine {
  text: string;
  color: string;
}
export interface GenerationProgress {
  version: number;
  errorCorrection: string;
  attempts: number;
}
interface Candidate {
  pixels: Uint8ClampedArray;
  moduleCount: number;
  version: number;
  errorCorrection: string;
  mask: number;
  attempts: number;
}
interface Glyph {
  width: number;
  height: number;
  xOffset: number;
  yOffset: number;
  advance: number;
  rows: boolean[][];
}
interface Bitmap {
  width: number;
  height: number;
  data: Uint8Array;
}
interface TextOverlay {
  width: number;
  height: number;
  foreground: Uint8Array;
  whiteArea: Uint8Array;
  colors: Uint8Array;
}

const ERROR_LEVELS = ["H", "Q", "M", "L"] as const;
let fontPromise: Promise<Map<string, Glyph>> | null = null;

function parseBdf(source: string): Map<string, Glyph> {
  const glyphs = new Map<string, Glyph>();
  let encoding = -1,
    advance = 0,
    box = [0, 0, 0, 0],
    bitmapRows: string[] = [];
  let readingBitmap = false;
  for (const rawLine of source.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (line.startsWith("STARTCHAR ")) {
      encoding = -1;
      advance = 0;
      box = [0, 0, 0, 0];
      bitmapRows = [];
      readingBitmap = false;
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
      if (encoding >= 0)
        glyphs.set(String.fromCodePoint(encoding), { width, height, xOffset, yOffset, advance, rows });
      readingBitmap = false;
    } else if (readingBitmap && line) bitmapRows.push(line);
  }
  return glyphs;
}

import fontSource from "./font";
function loadTiny5() {
  return (fontPromise ??= Promise.resolve(parseBdf(fontSource)));
}

function textBitmap(text: string, font: Map<string, Glyph>): Bitmap {
  const positioned: Array<{ glyph: Glyph; penX: number }> = [];
  const unsupported: string[] = [];
  let penX = 0;
  for (const character of Array.from(text)) {
    const glyph = font.get(character);
    if (!glyph) {
      unsupported.push(`U+${character.codePointAt(0)!.toString(16).toUpperCase().padStart(4, "0")}`);
      continue;
    }
    if (glyph.width && glyph.height) positioned.push({ glyph, penX });
    penX += glyph.advance;
  }
  if (unsupported.length)
    throw new ImprintError(`Tiny5 does not contain: ${unsupported.join(", ")}`, "UNSUPPORTED_GLYPH");
  if (!positioned.length) throw new Error("Each line needs at least one visible character.");
  const minX = Math.min(...positioned.map(({ glyph, penX: x }) => x + glyph.xOffset));
  const maxX = Math.max(...positioned.map(({ glyph, penX: x }) => x + glyph.xOffset + glyph.width));
  const minY = Math.min(...positioned.map(({ glyph }) => glyph.yOffset));
  const maxY = Math.max(...positioned.map(({ glyph }) => glyph.yOffset + glyph.height));
  const width = maxX - minX,
    height = maxY - minY;
  const data = new Uint8Array(width * height);
  for (const { glyph, penX: x } of positioned) {
    const x0 = x + glyph.xOffset - minX;
    const y0 = maxY - (glyph.yOffset + glyph.height);
    glyph.rows.forEach((row, y) =>
      row.forEach((set, xx) => {
        if (set) data[(y0 + y) * width + x0 + xx] = 1;
      }),
    );
  }
  return { width, height, data };
}

function parseColor(color: string): [number, number, number] {
  const match = /^#([0-9a-f]{6})$/i.exec(color.trim());
  if (!match) throw new Error(`Invalid color: ${color}`);
  return [0, 2, 4].map((offset) => Number.parseInt(match[1].slice(offset, offset + 2), 16)) as [
    number,
    number,
    number,
  ];
}

function dilate(source: Uint8Array, width: number, height: number): Uint8Array {
  const result = new Uint8Array(source.length);
  for (let y = 0; y < height; y++)
    for (let x = 0; x < width; x++) {
      if (!source[y * width + x]) continue;
      for (let dy = -1; dy <= 1; dy++)
        for (let dx = -1; dx <= 1; dx++) {
          const xx = x + dx,
            yy = y + dy;
          if (xx >= 0 && xx < width && yy >= 0 && yy < height) result[yy * width + xx] = 1;
        }
    }
  return result;
}

function makeOverlay(bitmaps: Bitmap[], lines: TextLine[], mode: BackgroundMode): TextOverlay {
  const textWidth = Math.max(...bitmaps.map((bitmap) => bitmap.width));
  const textHeight = bitmaps.reduce((sum, bitmap) => sum + bitmap.height, 0) + bitmaps.length - 1;
  const width = textWidth + 2,
    height = textHeight + 2;
  const foreground = new Uint8Array(width * height),
    colors = new Uint8Array(width * height * 3);
  const bounds: Array<{ x: number; y: number; bitmap: Bitmap }> = [];
  let lineY = 1;
  bitmaps.forEach((bitmap, index) => {
    const lineX = 1 + Math.floor((textWidth - bitmap.width) / 2);
    const rgb = parseColor(lines[index].color);
    bounds.push({ x: lineX, y: lineY, bitmap });
    for (let y = 0; y < bitmap.height; y++)
      for (let x = 0; x < bitmap.width; x++) {
        if (!bitmap.data[y * bitmap.width + x]) continue;
        const target = (lineY + y) * width + lineX + x;
        foreground[target] = 1;
        colors[target * 3] = rgb[0];
        colors[target * 3 + 1] = rgb[1];
        colors[target * 3 + 2] = rgb[2];
      }
    lineY += bitmap.height + 1;
  });
  let whiteArea = new Uint8Array(width * height);
  if (mode === "block") whiteArea.fill(1);
  else if (mode === "lines") {
    for (const { x, y, bitmap } of bounds)
      for (let yy = y - 1; yy <= y + bitmap.height; yy++)
        for (let xx = x - 1; xx <= x + bitmap.width; xx++) whiteArea[yy * width + xx] = 1;
  } else {
    const silhouette = new Uint8Array(width * height);
    for (const { x: lineX, y: lineY, bitmap } of bounds)
      for (let y = 0; y < bitmap.height; y++) {
        let left = bitmap.width,
          right = -1;
        for (let x = 0; x < bitmap.width; x++)
          if (bitmap.data[y * bitmap.width + x]) {
            left = Math.min(left, x);
            right = Math.max(right, x);
          }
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
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const index = (y * size + x) * 4,
        value = qr.modules.get(y, x) ? 0 : 255;
      pixels[index] = value;
      pixels[index + 1] = value;
      pixels[index + 2] = value;
      pixels[index + 3] = 255;
    }
  const x0 = Math.floor((size - overlay.width) / 2),
    y0 = Math.floor((size - overlay.height) / 2);
  for (let y = 0; y < overlay.height; y++)
    for (let x = 0; x < overlay.width; x++) {
      const oi = y * overlay.width + x,
        destination = ((y0 + y) * size + x0 + x) * 4;
      if (overlay.whiteArea[oi])
        pixels[destination] = pixels[destination + 1] = pixels[destination + 2] = 255;
      if (overlay.foreground[oi]) {
        pixels[destination] = overlay.colors[oi * 3];
        pixels[destination + 1] = overlay.colors[oi * 3 + 1];
        pixels[destination + 2] = overlay.colors[oi * 3 + 2];
      }
    }
  return pixels;
}

function decoderImage(modulePixels: Uint8ClampedArray, moduleCount: number, scale = 4, border = 4) {
  const dimension = (moduleCount + border * 2) * scale;
  const output = new Uint8ClampedArray(dimension * dimension * 4);
  output.fill(255);
  for (let my = 0; my < moduleCount; my++)
    for (let mx = 0; mx < moduleCount; mx++) {
      const source = (my * moduleCount + mx) * 4;
      for (let dy = 0; dy < scale; dy++)
        for (let dx = 0; dx < scale; dx++) {
          const x = (mx + border) * scale + dx,
            y = (my + border) * scale + dy,
            target = (y * dimension + x) * 4;
          output[target] = modulePixels[source];
          output[target + 1] = modulePixels[source + 1];
          output[target + 2] = modulePixels[source + 2];
          output[target + 3] = 255;
        }
    }
  return { data: output, width: dimension, height: dimension };
}

const nextFrame = () => new Promise<void>((resolve) => setTimeout(resolve, 0));

export type Color = string | [number, number, number];
export interface TextImprint {
  type: "text";
  font?: "Tiny5";
  text: string | string[];
  colors?: Color | Color[];
  background?: BackgroundMode;
}
export type Imprint = TextImprint;
export interface GenerateOptions {
  data: string;
  imprint?: string | string[] | Imprint | null;
  colors?: Color | Color[];
  background?: BackgroundMode;
  encoding?: "auto" | "byte";
  profile?: Profile;
  minVersion?: number;
  maxVersion?: number;
  minErrorCorrection?: "H" | "Q" | "M" | "L";
  onProgress?: (progress: GenerationProgress) => void;
}

export class ImprintError extends Error {
  constructor(
    message: string,
    readonly code = "INVALID_OPTION",
  ) {
    super(message);
  }
}

function color(value: unknown): string {
  if (typeof value === "string" && /^#([\da-f]{3}|[\da-f]{6})$/i.test(value))
    return (value.length === 4 ? value.replace(/[^#]/g, "$&$&") : value).toLowerCase();
  if (
    Array.isArray(value) &&
    value.length === 3 &&
    value.every((v) => Number.isInteger(v) && v >= 0 && v <= 255)
  )
    return "#" + value.map((v) => v.toString(16).padStart(2, "0")).join("");
  throw new ImprintError("Use #RGB, #RRGGBB or RGB triplets", "INVALID_IMPRINT");
}
function normalize({ imprint, colors, background }: GenerateOptions) {
  if (imprint == null || (typeof imprint === "object" && !Array.isArray(imprint))) {
    if (colors !== undefined || background !== undefined)
      throw new ImprintError("Flat styling requires a string or list imprint");
    if (imprint == null) return null;
    if (
      imprint.type !== "text" ||
      (imprint.font !== undefined && imprint.font !== "Tiny5") ||
      Object.keys(imprint).some((k) => !["type", "font", "text", "colors", "background"].includes(k))
    )
      throw new ImprintError("Unsupported imprint", "INVALID_IMPRINT");
    ({ colors, background } = imprint);
    imprint = imprint.text;
  }
  const text = Array.isArray(imprint) ? [...imprint] : [imprint];
  if (
    !text.length ||
    text.length > 177 ||
    text.some((t) => typeof t !== "string" || !t.trim() || /[\r\n]/.test(t) || t.length > 177)
  )
    throw new ImprintError("Supply nonblank individual lines", "INVALID_IMPRINT");
  const palette =
    Array.isArray(colors) && typeof colors[0] !== "number"
      ? colors.map(color)
      : text.map(() => color(colors === undefined ? "#000000" : colors));
  if (palette.length !== text.length) throw new ImprintError("Supply one color per line", "INVALID_IMPRINT");
  if (background === undefined) background = "block";
  if (!["block", "lines", "outline"].includes(background)) throw new ImprintError("Invalid background");
  return { type: "text" as const, font: "Tiny5" as const, text, colors: palette, background };
}

export class QRResult {
  readonly algorithmVersion = "0.4";
  readonly #pixels: Uint8ClampedArray;
  readonly version: number;
  readonly errorCorrection: string;
  readonly mask: number;
  readonly moduleCount: number;
  readonly attempts: number;
  constructor(
    q: Candidate,
    readonly data: string,
    readonly imprint: ReturnType<typeof normalize>,
    readonly profile: Profile,
    readonly encoding: "auto" | "byte",
    readonly minVersion: number,
    readonly maxVersion: number,
    readonly minErrorCorrection: "H" | "Q" | "M" | "L",
    readonly diagnostics: Readonly<{ validMasks: number; resilienceScore: number | null }>,
    readonly scale = 16,
    readonly border = 4,
  ) {
    this.#pixels = q.pixels.slice();
    this.version = q.version;
    this.errorCorrection = q.errorCorrection;
    this.mask = q.mask;
    this.moduleCount = q.moduleCount;
    this.attempts = q.attempts;
    if (imprint) {
      Object.freeze(imprint.text);
      Object.freeze(imprint.colors);
      Object.freeze(imprint);
    }
    Object.freeze(this);
  }
  get pixels() {
    return this.#pixels.slice();
  }
  private options() {
    const { data, imprint, profile, encoding, minVersion, maxVersion, minErrorCorrection } = this;
    return { data, imprint, profile, encoding, minVersion, maxVersion, minErrorCorrection };
  }
  regenerate(changes: Partial<GenerateOptions> = {}) {
    const base: GenerateOptions = this.options();
    if (
      this.imprint &&
      changes.imprint !== null &&
      (typeof changes.imprint !== "object" || Array.isArray(changes.imprint))
    )
      Object.assign(base, {
        imprint: this.imprint.text,
        colors: this.imprint.colors,
        background: this.imprint.background,
      });
    return run({ ...base, ...changes }, this.scale, this.border);
  }
  private renderArgs({ scale = this.scale, border = this.border, metadata = true }: RenderOptions) {
    const json = metadata
      ? JSON.stringify({
          format: "imprintqr",
          formatVersion: 1,
          algorithmVersion: this.algorithmVersion,
          ...this.options(),
          scale,
          border,
        })
      : "";
    return [this.#pixels, this.moduleCount, scale, border, json] as const;
  }
  toPNG(options: RenderOptions = {}) {
    return png(...this.renderArgs(options));
  }
  toSVG(options: RenderOptions = {}) {
    return svg(...this.renderArgs(options));
  }
}

export async function load(file: Blob | Uint8Array) {
  const { data, imprint, profile, encoding, minVersion, maxVersion, minErrorCorrection, scale, border } =
    await settings(file);
  if (imprint !== null && (imprint?.type !== "text" || imprint.font !== "Tiny5"))
    throw new ImprintError("Unsupported imprint");
  return run({ data, imprint, profile, encoding, minVersion, maxVersion, minErrorCorrection }, scale, border);
}

export async function generate(options: GenerateOptions) {
  return run(options, 16, 4);
}

async function run(options: GenerateOptions, scale: number, border: number) {
  const {
    data: payloadText,
    profile = "resilient",
    encoding = "byte",
    minVersion = 1,
    maxVersion = 40,
    minErrorCorrection = "L",
    onProgress,
  } = options;
  for (const key of Object.keys(options))
    if (
      ![
        "data",
        "imprint",
        "colors",
        "background",
        "profile",
        "encoding",
        "minVersion",
        "maxVersion",
        "minErrorCorrection",
        "onProgress",
      ].includes(key)
    )
      throw new ImprintError("Unknown option " + key);
  if (
    !Number.isInteger(minVersion) ||
    !Number.isInteger(maxVersion) ||
    minVersion < 1 ||
    minVersion > maxVersion ||
    maxVersion > 40 ||
    !ERROR_LEVELS.includes(minErrorCorrection)
  )
    throw new ImprintError("Invalid QR constraints", "CONSTRAINT");
  const imprint = normalize(options);
  const lines = imprint?.text.map((text, i) => ({ text, color: imprint.colors[i] })) ?? [];
  const mode = imprint?.background ?? "block";
  const finish = (q: Candidate, validMasks = 1, resilienceScore: number | null = null) => {
    dimensions(q.moduleCount, scale, border);
    return new QRResult(
      q,
      payloadText,
      imprint,
      profile,
      encoding,
      minVersion,
      maxVersion,
      minErrorCorrection,
      Object.freeze({ validMasks, resilienceScore }),
      scale,
      border,
    );
  };
  if (profile !== "fast" && profile !== "resilient") throw new ImprintError("Invalid profile");
  if (typeof payloadText !== "string" || !payloadText.trim()) throw new ImprintError("Enter data to encode.");
  const [font, { default: QRCode }, { default: jsQR }] = await Promise.all([
    loadTiny5(),
    import("qrcode"),
    import("jsqr"),
  ]);
  if (encoding !== "auto" && encoding !== "byte") throw new ImprintError("Invalid encoding");
  if (new TextEncoder().encode(payloadText).length > (encoding === "byte" ? 2953 : 7089))
    throw new ImprintError("Data exceeds QR capacity", "CAPACITY_EXCEEDED");
  const payload: string | QRCodeTypes.QRCodeSegment[] =
    encoding === "byte" ? [{ mode: "byte", data: new TextEncoder().encode(payloadText) }] : payloadText;
  const overlay = lines.length
    ? makeOverlay(
        lines.map((line) => textBitmap(line.text, font)),
        lines,
        mode,
      )
    : {
        width: 0,
        height: 0,
        foreground: new Uint8Array(),
        whiteArea: new Uint8Array(),
        colors: new Uint8Array(),
      };
  if (overlay.width > 177 || overlay.height > 177)
    throw new ImprintError("Imprint exceeds QR dimensions", "CAPACITY_EXCEEDED");
  let attempts = 0;
  const minimumVersion = Math.max(minVersion, Math.ceil((Math.max(overlay.width, overlay.height) - 17) / 4));
  for (let version = minimumVersion; version <= maxVersion; version++)
    for (const errorCorrection of ERROR_LEVELS.slice(0, ERROR_LEVELS.indexOf(minErrorCorrection) + 1)) {
      const valid: Candidate[] = [];
      for (let mask = 0; mask < 8; mask++) {
        let qr: QRCodeTypes.QRCode;
        try {
          qr = QRCode.create(payload, {
            version,
            errorCorrectionLevel: errorCorrection,
            maskPattern: mask as QRCodeTypes.QRCodeMaskPattern,
          });
        } catch (error) {
          if (
            error instanceof Error &&
            /(code length overflow|cannot contain this amount of data|minimum version required)/i.test(
              error.message,
            )
          )
            break;
          throw error;
        }
        const pixels = overlayMatrix(qr, overlay);
        if (!pixels) continue;
        attempts++;
        onProgress?.({ version, errorCorrection, attempts });
        const validation = decoderImage(pixels, qr.modules.size);
        const decoded = jsQR(validation.data, validation.width, validation.height, {
          inversionAttempts: "dontInvert",
        });
        if (decoded?.data === payloadText) {
          const result = { pixels, moduleCount: qr.modules.size, version, errorCorrection, mask, attempts };
          if (profile === "fast") return finish(result);
          valid.push(result);
        }
        if (attempts % 4 === 0) await nextFrame();
      }
      if (!valid.length) continue;
      if (valid.length === 1) return finish({ ...valid[0], attempts });
      // Earlier candidates win tied scores, so an upper bound equal to best can stop.
      const ordered = valid
        .map((q) => ({ q, cost: penalty(q.pixels, q.moduleCount) }))
        .sort((a, b) => a.cost - b.cost || a.q.mask - b.q.mask);
      let best = -1,
        winner = ordered[0].q;
      for (const { q } of ordered) {
        let score = 0;
        for (let i = profiles.length - 1; i >= 0; i--) {
          if (score + ((i + 1) * (i + 2)) / 2 <= best) break;
          const [scale, sigma, angle] = profiles[i];
          const image = decoderImage(q.pixels, q.moduleCount, scale);
          const data = sample(image.data, image.width, sigma, angle);
          if (
            jsQR(data, image.width, image.height, { inversionAttempts: "dontInvert" })?.data === payloadText
          )
            score += i + 1;
          await nextFrame();
        }
        if (score > best) {
          best = score;
          winner = q;
        }
        if (best === 21) break;
      }
      return finish({ ...winner, attempts }, valid.length, best);
    }
  throw new ImprintError("No decodable QR within constraints", attempts ? "GENERATION" : "CAPACITY_EXCEEDED");
}

export function drawResult(
  canvas: HTMLCanvasElement,
  result: QRResult,
  scale = result.scale ?? 16,
  border = result.border ?? 4,
) {
  if (!Number.isInteger(scale) || scale < 1 || !Number.isInteger(border) || border < 4)
    throw new Error("Invalid scale or border");
  dimensions(result.moduleCount, scale, border);
  const image = decoderImage(result.pixels, result.moduleCount, scale, border);
  canvas.width = image.width;
  canvas.height = image.height;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("Canvas is unavailable.");
  context.putImageData(new ImageData(image.data, image.width, image.height), 0, 0);
}

// Browser Promise overloads. Keep the public declarations independent of @types/qrcode.
interface SizeOptions {
  scale?: number;
  margin?: number;
}
export type BrowserOptions = SizeOptions &
  (
    | Omit<GenerateOptions, "data">
    | {
        imprint?: undefined;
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
  const canvas = supplied ? (args[0] as HTMLCanvasElement) : undefined;
  const data = supplied ? args[1] : args[0];
  const options = (supplied ? args[2] : args[1]) as BrowserOptions | undefined;
  if (
    typeof data !== "string" ||
    (supplied && !canvas?.getContext) ||
    args.length > (supplied ? 3 : 2) ||
    (options !== undefined && (!options || typeof options !== "object"))
  )
    throw new TypeError("Expected optional canvas, string data and optional options. Use promises.");

  if (options?.imprint == null) {
    for (const key of [
      "colors",
      "background",
      "profile",
      "encoding",
      "onProgress",
      "minVersion",
      "maxVersion",
      "minErrorCorrection",
    ])
      if (options && key in options) throw new Error(key + " requires imprint");
    const qr = (await import("qrcode")).default;
    // The bundled browser renderer supports both overloads for either format.
    const render = qr[format] as (...args: BrowserArgs) => Promise<HTMLCanvasElement | string>;
    return render(...args);
  }

  const { scale = 16, margin = 4, ...generation } = options;
  for (const key of Object.keys(generation))
    if (
      ![
        "imprint",
        "colors",
        "background",
        "encoding",
        "profile",
        "onProgress",
        "minVersion",
        "maxVersion",
        "minErrorCorrection",
      ].includes(key)
    )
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

export default { generate, load, drawResult, toCanvas, toDataURL };
