import { generate } from "imprintqr";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import jsQR from "jsqr";
const cases = JSON.parse(readFileSync("test-vectors/cases.json"));
for (const profile of ["fast","resilient"]) for (const {url,mode,text,colors} of cases) {
  const lines = text.map((text,i)=>({text,color:colors[i]}));
  const {pixels,moduleCount:n,version,errorCorrection,mask} = await generate(url,lines,mode,undefined,"auto",profile);
  assert.equal(n,17+4*version);
  const side = (n+8)*8;
  const rgba = new Uint8ClampedArray(side*side*4).fill(255);
  for(let y=0;y<n*8;y++) for(let x=0;x<n*8;x++){
    const i = (Math.floor(y/8)*n+Math.floor(x/8))*4;
    rgba.set(pixels.subarray(i,i+4),4*((y+32)*side+x+32));
  }
  assert.equal(jsQR(rgba,side,side)?.data,url);
  console.log(mode,version,errorCorrection,mask);
}
await assert.rejects(generate("", [], "box"));
const byte = await generate("https://example.com/café/東京",
  [{text:"CAFE", color:"#0054a4"}], "boxes", undefined, "byte");
assert.equal(byte.version,4);
await assert.rejects(generate("test", [{text:"A",color:"#000000"}], "box", undefined, "invalid"));
await assert.rejects(generate("test", [{text:"A",color:"#000000"}], "box", undefined, "auto", "invalid"));
