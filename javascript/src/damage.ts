import type QRCodeTypes from "qrcode";
// The bundled, pinned encoder exposes its block tables only through internal paths.
// @ts-expect-error qrcode has no declarations for this module.
import tables from "qrcode/lib/core/error-correction-code.js";
// @ts-expect-error qrcode has no declarations for this module.
import utils from "qrcode/lib/core/utils.js";

export function damage(qr: QRCodeTypes.QRCode, pixels: Uint8ClampedArray, threshold = 128000) {
  const { version, errorCorrectionLevel, modules } = qr;
  const blocks: number = tables.getBlocksCount(version, errorCorrectionLevel);
  const parity: number = tables.getTotalCodewordsCount(version, errorCorrectionLevel);
  const total: number = utils.getSymbolTotalCodewords(version);
  const data = total - parity;
  const shortLength = Math.floor(data / blocks);
  const longCount = data % blocks;
  const hits = new Uint16Array(blocks);
  let bit = 0, previous = -1, damagedCodewords = 0;
  // Read two columns at a time, skipping function cells and the vertical timing track.
  const n = modules.size;
  let upward = true;
  for (let right = n - 1; right > 0; right -= 2, upward = !upward) {
    if (right === 6) right--;
    for (let i = 0; i < n; i++) {
      const y = upward ? n - 1 - i : i;
      for (let x = right; x >= right - 1; x--) {
        if (modules.isReserved(y, x)) continue;
        const word = bit++ >>> 3;
        if (word === previous || word >= total) continue;
        const j = 4 * (y * n + x);
        const dark = 299 * pixels[j] + 587 * pixels[j + 1] + 114 * pixels[j + 2] < threshold;
        if (dark === Boolean(modules.get(y, x))) continue;
        // Short blocks skip the last data round. Parity starts a fresh round.
        const owner = word >= data ? (word - data) % blocks :
          word < shortLength * blocks ? word % blocks : blocks - longCount + word % blocks;
        hits[owner]++;
        damagedCodewords++;
        previous = word;
      }
    }
  }
  if (bit >>> 3 !== total) throw new Error("Unexpected QR layout");
  return { weakestMargin: Math.floor(parity / blocks / 2) - Math.max(...hits), damagedCodewords };
}

// @ts-expect-error qrcode exposes alignment centers without type declarations.
import alignment from "qrcode/lib/core/alignment-pattern.js";

export function alignmentChanges(version:number, pixels:Uint8ClampedArray) {
  let changed=0;
  for (const [y,x] of alignment.getPositions(version)) {
    for(let dy=-2;dy<=2;dy++) for(let dx=-2;dx<=2;dx++) {
      const j=4*((y+dy)*(17+4*version)+x+dx);
      const dark=299*pixels[j]+587*pixels[j+1]+114*pixels[j+2]<128000;
      if (dark !== (Math.max(Math.abs(dx),Math.abs(dy))!==1)) changed++;
    }
  }
  return changed;
}
