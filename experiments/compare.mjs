// Run after npm run build. Bundle private helpers for the experiment only.
import {build} from 'esbuild';
import {readFileSync} from 'node:fs';
const source = readFileSync('javascript/src/index.ts','utf8');
await build({stdin:{contents:source + '\nexport {loadTiny5, textBitmap, makeOverlay, overlayMatrix, decoderImage};',loader:'ts',resolveDir:process.cwd()+'/javascript/src'},bundle:true,format:'iife',globalName:'engine',outfile:'build/probe.js'});
await build({stdin:{contents:'import QR from "qrcode"; import decode from "jsqr"; Object.assign(globalThis,{QRCode:QR,jsQR:decode});',resolveDir:process.cwd()},bundle:true,outfile:'build/decoders.js'});
