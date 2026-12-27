// Only the geometry and RGB scanlines written by ImprintQR are supported.
export class DestinationMismatchError extends Error {
  readonly code = "DESTINATION_MISMATCH";
  constructor(
    readonly decoded: string,
    readonly stored: string,
  ) {
    super("Original QR destination differs from editable settings.");
  }
}
export class UnverifiedDesignError extends Error {
  readonly code = "UNVERIFIED_DESIGN";
  constructor(readonly stored: string) {
    super("The original QR could not be decoded. Check the stored destination before recovery.");
  }
}

export function svgPixels(xml: string, nativeSize = false) {
  const head =
    /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg" width="([1-9]\d{0,3})" height="\1" viewBox="0 0 ([1-9]\d{0,3}) \2" shape-rendering="crispEdges">(?:<metadata id="imprintqr">[A-Za-z0-9+/=]{1,90000}<\/metadata>)?<rect width="100%" height="100%" fill="white"\/>/.exec(
      xml,
    );
  if (!head) throw new Error("Unsupported SVG structure");
  const width = Number(head[1]),
    n = Number(head[2]);
  if (n < 29 || n > (nativeSize ? 8192 : 1536) || width > 8192 || width % n) throw new Error("Invalid SVG dimensions");
  const scale = nativeSize ? width / n : Math.min(8, Math.floor(1536 / n)),
    side = n * scale;
  const rgba = new Uint8ClampedArray(side * side * 4).fill(255);
  const path = /<path fill="#([a-f0-9]{6})" d="/y;
  const cell = /M(0|[1-9]\d{0,3}) (0|[1-9]\d{0,3})h1v1h-1z/y;
  let pos = head[0].length,
    count = 0;
  while (xml.startsWith("<path", pos)) {
    path.lastIndex = pos;
    const match = path.exec(xml);
    if (!match) throw new Error("Unsupported SVG path");
    const rgb = match[1].match(/../g)!.map((v) => parseInt(v, 16));
    pos = path.lastIndex;
    while (xml[pos] === "M") {
      cell.lastIndex = pos;
      const square = cell.exec(xml);
      if (!square || ++count > 177 ** 2) throw new Error("Invalid SVG module");
      const x = Number(square[1]),
        y = Number(square[2]);
      if (x >= n || y >= n) throw new Error("SVG module outside grid");
      for (let r = 0; r < scale; r++)
        for (let c = 0; c < scale; c++) rgba.set(rgb, 4 * ((y * scale + r) * side + x * scale + c));
      pos = cell.lastIndex;
    }
    if (!xml.startsWith('"/>', pos)) throw new Error("Unsupported SVG path");
    pos += 3;
  }
  if (xml.slice(pos) !== "</svg>") throw new Error("Unsupported SVG structure");
  return { rgba, side };
}

function paeth(a: number, b: number, c: number) {
  const p = a + b - c,
    da = Math.abs(p - a),
    db = Math.abs(p - b),
    dc = Math.abs(p - c);
  return da <= db && da <= dc ? a : db <= dc ? b : c;
}

// Decode non-interlaced 8-bit RGB PNGs, including Pillow's adaptive row filters.
// Bound output by IHDR and keep only two rows plus a sampled verification image.
export async function pngPixels(chunks: Uint8Array[], size: number, nativeSize = false) {
  const stream = new Blob(chunks.map((c) => c.slice()))
    .stream()
    .pipeThrough(new DecompressionStream("deflate"));
  const step = nativeSize ? 1 : Math.max(1, Math.ceil(size / 1536)),
    side = Math.ceil(size / step);
  const rgba = new Uint8ClampedArray(side * side * 4).fill(255);
  let row = new Uint8Array(size * 3),
    prev = new Uint8Array(size * 3);
  let y = 0,
    x = -1,
    filter = 0;
  const reader = stream.getReader();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      for (const byte of value) {
        if (y >= size) throw new Error("Excess PNG data");
        if (x === -1) {
          if (byte > 4) throw new Error("Invalid PNG filter");
          filter = byte;
          x = 0;
          continue;
        }
        const left = x >= 3 ? row[x - 3] : 0,
          above = prev[x],
          corner = x >= 3 ? prev[x - 3] : 0;
        row[x] =
          byte +
          (filter === 0
            ? 0
            : filter === 1
              ? left
              : filter === 2
                ? above
                : filter === 3
                  ? (left + above) >> 1
                  : paeth(left, above, corner));
        if (++x === row.length) {
          if (y % step === 0)
            for (let k = 0; k < side; k++) {
              const i = k * step * 3,
                j = ((y / step) * side + k) * 4;
              rgba[j] = row[i];
              rgba[j + 1] = row[i + 1];
              rgba[j + 2] = row[i + 2];
            }
          [row, prev] = [prev, row];
          y++;
          x = -1;
        }
      }
    }
  } finally {
    await reader.cancel();
  }
  if (y !== size) throw new Error("Truncated PNG data");
  return { rgba, side };
}

