import { svgPixels, pngPixels, DestinationMismatchError, UnverifiedDesignError } from "./verify.js";
const encoder = new TextEncoder();
const decoder = new TextDecoder("utf-8", { fatal: true });
const bytes = (s: string) => encoder.encode(s);
const signature = Uint8Array.of(137, 80, 78, 71, 13, 10, 26, 10);
const prefix = bytes("ImprintQR" + "\0".repeat(5));
function join(...arrays: Uint8Array[]) {
  const out = new Uint8Array(arrays.reduce((n, a) => n + a.length, 0));
  let offset = 0;
  for (const a of arrays) {
    out.set(a, offset);
    offset += a.length;
  }
  return out;
}
function uint(n: number) {
  const a = new Uint8Array(4);
  new DataView(a.buffer).setUint32(0, n);
  return a;
}
function crc(a: Uint8Array) {
  let value = -1;
  for (const b of a) {
    value ^= b;
    for (let i = 0; i < 8; i++) value = (value >>> 1) ^ (value & 1 ? 0xedb88320 : 0);
  }
  return ~value >>> 0;
}
function chunk(type: string, data: Uint8Array) {
  const body = join(bytes(type), data);
  return join(uint(data.length), body, uint(crc(body)));
}

export interface RenderOptions {
  scale?: number;
  border?: number;
  metadata?: boolean;
}
export function dimensions(n: number, scale: number, border: number) {
  if (
    !Number.isInteger(scale) ||
    !Number.isInteger(border) ||
    scale < 1 ||
    border < 4 ||
    (n + 2 * border) * scale > 8192
  )
    throw new Error("Use integer scale >= 1, border >= 4 and at most 8192 pixels per side");
  return n + 2 * border;
}

export async function png(p: Uint8ClampedArray, n: number, scale: number, border: number, json: string) {
  const side = dimensions(n, scale, border) * scale;
  const stride = 1 + side * 3;
  // Produce bounded batches on demand. No full-size uncompressed RGB buffer.
  let y = 0;
  const rows = new ReadableStream<Uint8Array<ArrayBuffer>>({
    pull(controller) {
      const count = Math.min(side - y, Math.max(1, Math.floor(262144 / stride)));
      const batch = new Uint8Array(stride * count).fill(255);
      // A batch can cross module rows, so build each distinct scanline once.
      for (let start = 0; start < count;) {
        const line = y + start;
        const moduleY = Math.floor(line / scale) - border;
        const offset = start * stride;
        batch[offset] = 0;
        if (moduleY >= 0 && moduleY < n) {
          let dest = offset + 1 + border * scale * 3;
          for (let x = 0; x < n; x++) {
            const i = (moduleY * n + x) * 4;
            for (let k = 0; k < scale; k++) {
              batch[dest++] = p[i];
              batch[dest++] = p[i + 1];
              batch[dest++] = p[i + 2];
            }
          }
        }
        const repeat = Math.min(count - start, scale - (line % scale));
        for (let k = 1; k < repeat; k++)
          batch.copyWithin(offset + k * stride, offset, offset + stride);
        start += repeat;
      }
      controller.enqueue(batch);
      y += count;
      if (y === side) controller.close();
    },
  });
  const compressed = rows.pipeThrough(new CompressionStream("deflate"));
  return join(
    signature,
    chunk("IHDR", join(uint(side), uint(side), Uint8Array.of(8, 2, 0, 0, 0))),
    json ? chunk("iTXt", join(prefix, bytes(json))) : new Uint8Array(),
    chunk("IDAT", new Uint8Array(await new Response(compressed).arrayBuffer())),
    chunk("IEND", new Uint8Array()),
  );
}

export function svg(p: Uint8ClampedArray, n: number, scale: number, border: number, json: string) {
  const width = dimensions(n, scale, border);
  const paths = new Map<string, string>();
  for (let i = 0; i < n * n; i++) {
    const rgb = Array.from(p.slice(4 * i, 4 * i + 3), (b) => b.toString(16).padStart(2, "0")).join("");
    if (rgb !== "ffffff")
      paths.set(
        rgb,
        (paths.get(rgb) ?? "") + "M" + ((i % n) + border) + " " + (Math.floor(i / n) + border) + "h1v1h-1z",
      );
  }
  const meta = json
    ? '<metadata id="imprintqr">' + btoa(String.fromCharCode(...bytes(json))) + "</metadata>"
    : "";
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" width="' +
    width * scale +
    '" height="' +
    width * scale +
    '" viewBox="0 0 ' +
    width +
    " " +
    width +
    '" shape-rendering="crispEdges">' +
    meta +
    '<rect width="100%" height="100%" fill="white"/>' +
    Array.from(paths, ([rgb, d]) => '<path fill="#' + rgb + '" d="' + d + '"/>').join("") +
    "</svg>"
  );
}

export function readPng(a: Uint8Array, found: Uint8Array[] = []) {
  if (!signature.every((b, i) => a[i] === b)) throw new Error("Missing PNG signature");
  const view = new DataView(a.buffer, a.byteOffset, a.byteLength);
  const chunks: Uint8Array[] = [];
  let size = 0,
    ended = false,
    seenText = false;
  for (let i = 8; i + 12 <= a.length;) {
    const end = i + 8 + view.getUint32(i);
    if (end + 4 > a.length || crc(a.subarray(i + 4, end)) !== view.getUint32(end))
      throw new Error("Corrupt PNG");
    const type = decoder.decode(a.subarray(i + 4, i + 8));
    if (type === "IHDR" && i === 8 && end === i + 21) {
      size = view.getUint32(i + 8);
      if (
        !size ||
        size > 8192 ||
        size !== view.getUint32(i + 12) ||
        ![8, 2, 0, 0, 0].every((v, k) => a[i + 16 + k] === v)
      )
        throw new Error("Unsupported PNG dimensions or format");
    } else if (type === "iTXt" && !seenText && !chunks.length && size) {
      seenText = true;
      if (prefix.every((b, k) => a[i + 8 + k] === b)) found.push(a.subarray(i + 8 + prefix.length, end));
    } else if (type === "IDAT" && size && chunks.length < 4093) {
      chunks.push(a.subarray(i + 8, end));
    } else if (type === "IEND" && end === i + 8 && end + 4 === a.length && chunks.length) {
      ended = true;
      break;
    } else throw new Error("Unsupported PNG structure");
    i = end + 4;
  }
  if (!ended) throw new Error("Incomplete PNG");
  return { chunks, size };
}

// Only read ImprintQR settings. Never inject or execute SVG markup.
export async function settings(file: Blob | Uint8Array, allowUnverified: boolean) {
  if ((file instanceof Uint8Array ? file.length : file.size) > 16777216)
    throw new Error("File exceeds 16 MiB");
  const a = file instanceof Uint8Array ? file : new Uint8Array(await file.arrayBuffer());
  let artwork: () => ReturnType<typeof svgPixels> | ReturnType<typeof pngPixels>;
  const found: Uint8Array[] = [];
  if (signature.every((b, i) => a[i] === b)) {
    const {chunks, size} = readPng(a, found);
    artwork = () => pngPixels(chunks, size);
  } else {
    const xml = decoder.decode(a);
    artwork = () => svgPixels(xml);
    if (xml.startsWith("<svg "))
      for (const m of xml.matchAll(/<metadata id="imprintqr">([A-Za-z0-9+/=]{1,90000})<\/metadata>/g))
        found.push(Uint8Array.from(atob(m[1]), (c) => c.charCodeAt(0)));
  }
  if (found.length !== 1 || found[0].length > 65536) throw new Error("Missing or invalid ImprintQR settings");
  const s = JSON.parse(decoder.decode(found[0]));
  if (s?.format !== "imprintqr" || s.formatVersion !== 1)
    throw new Error("Unsupported ImprintQR design format (expected version 1)");
  const fields = [
    "format", "formatVersion", "algorithmVersion", "data", "imprint",
    "encoding", "minVersion", "maxVersion", "minErrorCorrection", "border", "scale",
  ];
  if (Object.keys(s).length !== fields.length || !fields.every((key) => Object.hasOwn(s, key)))
    throw new Error("Unexpected or missing ImprintQR settings");
  if (typeof s.data !== "string" || !s.data.trim()) throw new Error("Invalid destination");
  const { rgba, side } = await artwork();
  const { default: jsQR } = await import("jsqr");
  const decoded = jsQR(rgba, side, side, { inversionAttempts: "dontInvert" });
  if (decoded && decoded.data !== s.data) throw new DestinationMismatchError(decoded.data, s.data);
  if (!decoded && !allowUnverified) throw new UnverifiedDesignError(s.data);
  return s;
}

