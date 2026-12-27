import { generate } from "imprintqr";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import jsQR from "jsqr";
const cases = JSON.parse(readFileSync("test-vectors/cases.json"));
for (const profile of ["fast","resilient"]) for (const options of cases) {
  const {data:url, background:mode} = options;
  const {pixels,moduleCount:n,version,errorCorrection,mask} = await generate({...options,profile});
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
const options = {data:"https://example.com/café/東京", imprint:"CAFE", colors:"#0054a4", background:"lines"};
const byte = await generate(options);
assert.equal(byte.version,5);
assert.deepEqual(byte, await generate({...options,encoding:"byte",profile:"resilient"}));
for (const invalid of [{data:""}, {colors:[]}, {encoding:"invalid"}, {profile:"invalid"}])
  await assert.rejects(generate({...options,...invalid}));
await generate({data:"1234567890",imprint:"A",encoding:"auto"});

// Fixed byte-mode source grids use explicit parameters, independent of decoder choices.
const {default:encoder} = await import("qrcode");
for (const {data,version,ec,mask,rows} of JSON.parse(readFileSync("test-vectors/byte-grids.json"))) {
  const {modules}=encoder.create([{mode:"byte",data:new TextEncoder().encode(data)}],
    {version,errorCorrectionLevel:ec,maskPattern:mask});
  assert.equal(modules.size,rows.length);
  assert.equal(modules.data.join(""),rows.join(""));
}

const fragile = {
  data:"https://development.example.org/go/58ET3VL5",
  imprint:"GEOG001", colors:"#959595", background:"outline",
};
for (const profile of ["fast","resilient"]) {
  await assert.rejects(generate({...fragile,profile,maxVersion:5}), {code:"GENERATION"});
  const q = await generate({...fragile,profile});
  assert.deepEqual([q.version,q.errorCorrection,q.imprint.text],[6,"H",["GEOG001"]]);
  assert(q.diagnostics.weakestMargin >= 1);
  if (profile === "resilient")
    assert.deepEqual([q.mask,q.diagnostics.weakestMargin,q.diagnostics.damagedCodewords],[6,5,33]);
}
const sized = await generate({...fragile,scale:7,border:5});
assert.equal(sized.scale,7);
assert.equal(sized.border,5);
assert.equal((await sized.regenerate({scale:8})).scale,8);
await assert.rejects(sized.toPNG({scale:0}));
assert.throws(()=>sized.toSVG({border:3}));
