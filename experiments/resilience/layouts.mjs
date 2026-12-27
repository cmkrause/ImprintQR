// Exercise the bundled TypeScript mapping across every level, including unequal blocks.
import QRCode from "qrcode";
import {damage} from "../../javascript/src/damage.ts";
const results = [];
for (let version=1; version<=40; version++) {
  for (const level of "HQML") {
    const qr = QRCode.create([{data:"x",mode:"byte"}],{version,errorCorrectionLevel:level,maskPattern:0});
    const pixels = new Uint8ClampedArray(qr.modules.data.length*4);
    for (let i=0; i<qr.modules.data.length; i++) {
      const flip = (i*17+Math.floor(i/31))%59 < 3;
      pixels.fill(Boolean(qr.modules.data[i])===flip ? 255 : 0, 4*i, 4*i+3);
      pixels[4*i+3]=255;
    }
    const {weakestMargin,damagedCodewords} = damage(qr,pixels);
    results.push([version,level,weakestMargin,damagedCodewords]);
  }
}
console.log(JSON.stringify(results));
