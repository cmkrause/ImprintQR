// qrcode 1.5.4 lacks ECI segments. Extend its bit writer in memory only.
// ImprintQR supplies an explicit byte array for byte mode and a string for auto.
// Preserve the encoder's original segmentation, interleaving and mask logic.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

export function eciPlugin() {
  return {
    name: "imprintqr-utf8",
    setup(build) {
      let found = false;
      build.onLoad({filter: /[\\/]qrcode[\\/]lib[\\/]core[\\/]qrcode\.js$/}, ({path}) => {
        const version = JSON.parse(readFileSync("node_modules/qrcode/package.json", "utf8")).version;
        assert.equal(version, "1.5.4", "Review ECI adapter before updating qrcode");
        let contents = readFileSync(path, "utf8");
        function change(anchor, replacement) {
          assert.equal(contents.split(anchor).length, 2, "Unexpected qrcode source: " + anchor);
          contents = contents.replace(anchor, replacement);
        }
        change("function createData (version, errorCorrectionLevel, segments)",
               "function createData (version, errorCorrectionLevel, segments, utf8)");
        change("= createData(version, errorCorrectionLevel, segments)",
               "= createData(version, errorCorrectionLevel, segments, Array.isArray(data) && data.length === 1 && data[0].mode === 'byte' && data[0].data instanceof Uint8Array && data[0].data.some(b => b > 127))");
        change("const buffer = new BitBuffer()", `const buffer = new BitBuffer()
          if (utf8) { buffer.put(7, 4); buffer.put(26, 8) }`);
        change("// Add a terminator.", `if (buffer.getLengthInBits() > dataTotalCodewordsBits) {
          throw new Error('code length overflow (UTF-8 ECI)')
        }`);
        found = true;
        return { contents, loader: "js" };
      });
      build.onEnd(() => { assert(found, "QR encoder missing from ECI-enabled bundle"); });
    },
  };
}
