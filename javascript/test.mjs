import { generate } from "imprintqr";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import jsQR from "jsqr";
const cases = JSON.parse(readFileSync("test-vectors/cases.json"));
for (const options of cases) {
  const {data:url, background:mode} = options;
  const {pixels,moduleCount:n,version,errorCorrection,mask} = await generate({...options});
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
const amber = await generate({
  data: "ROOM 663 PASS QJ61CRWMLE", imprint: "2027", colors: "#f58220", background: "lines",
});
assert.deepEqual([amber.version, amber.errorCorrection, amber.mask], [5, "H", 2]);
const byte = await generate(options);
assert.equal(byte.version,5);
assert.deepEqual(Object.keys(byte.diagnostics).sort(),["alignmentChanges","damagedCodewords","encodingRecovered","minimumReserve","weakestMargin"]);
const settings=JSON.parse(Buffer.from(byte.toSVG().match(/<metadata id="imprintqr">([^<]+)/)[1],"base64").toString());
assert.equal(settings.formatVersion,1);
assert.equal(settings.algorithmVersion,"0.8");
assert(!("profile" in settings));
assert.deepEqual(byte, await generate({...options,encoding:"byte"}));
for (const invalid of [{data:""}, {colors:[]}, {encoding:"invalid"}, {profile:"fast"}])
  await assert.rejects(generate({...options,...invalid}));
await generate({data:"1234567890",imprint:"A",encoding:"auto"});

// Fixed byte-mode source grids use explicit parameters, independent of decoder choices.
const {build} = await import("esbuild");
const {eciPlugin} = await import("../tools/eci.mjs");
await build({entryPoints:["qrcode/lib/core/qrcode.js"],bundle:true,platform:"node",
  outfile:"build/vector-encoder.cjs",plugins:[eciPlugin()]});
const {default:encoder} = await import("../build/vector-encoder.cjs");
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
{
  await assert.rejects(generate({...fragile,maxVersion:5}), {code:"GENERATION"});
  const q = await generate({...fragile});
  assert.deepEqual([q.version,q.errorCorrection,q.imprint.text],[6,"H",["GEOG001"]]);
  assert(q.diagnostics.weakestMargin >= 1);
  assert.deepEqual([q.mask,q.diagnostics.weakestMargin,q.diagnostics.damagedCodewords],[6,5,33]);
}
const sized = await generate({...fragile,scale:7,border:5});
assert.equal(sized.scale,7);
assert.equal(sized.border,5);
assert.equal((await sized.regenerate({scale:8})).scale,8);
await assert.rejects(sized.toPNG({scale:0}));
assert.throws(()=>sized.toSVG({border:3}));

// Exercise repeated PNG rows that straddle compression batches, including custom borders.
const { inflateSync } = await import("node:zlib");
const large = await generate({data:"https://example.org/menu",imprint:"MENU"});
const scale=23, border=5, side=(large.moduleCount+2*border)*scale;
const png=Buffer.from(await large.toPNG({scale,border,metadata:false}));
const parts=[];
for (let offset=8; offset<png.length;) {
  const length=png.readUInt32BE(offset);
  if (png.toString("ascii",offset+4,offset+8)==="IDAT")
    parts.push(png.subarray(offset+8,offset+8+length));
  offset+=length+12;
}
const raw=inflateSync(Buffer.concat(parts));
const pixels=large.pixels;
assert.equal(raw.length,(side*3+1)*side);
for (let y=0; y<side; y++) {
  const row=Math.floor(y/scale)-border;
  const start=y*(side*3+1);
  assert.equal(raw[start],0);
  for (let x=0; x<side; x++) {
    const col=Math.floor(x/scale)-border;
    const inside=row>=0 && row<large.moduleCount && col>=0 && col<large.moduleCount;
    const src=(row*large.moduleCount+col)*4;
    for (let k=0;k<3;k++)
      assert.equal(raw[start+1+3*x+k],inside?pixels[src+k]:255);
  }
}

const compact = await generate({
  data:"https://example.org/menu/0",imprint:"2027",background:"outline",
  colors:"#1b4840",maxVersion:4,minErrorCorrection:"H",
});
assert(compact.diagnostics.encodingRecovered);
assert.deepEqual([compact.version,compact.errorCorrection,compact.mask,compact.diagnostics.minimumReserve],[4,"H",0,1]);
assert.equal(sized.recommendedPixels,(sized.moduleCount+10)*4);
assert.equal(sized.pixelsPerModule(500,sized.preferredPixels),6);
assert.throws(()=>sized.pixelsPerModule(0));
assert(!byte.diagnostics.encodingRecovered);
for (const {data,mask} of JSON.parse(readFileSync("test-vectors/recovery.json"))) {
  const opts = {data,maxVersion:4,minErrorCorrection:"H"};
  const q = await generate({...opts,imprint:"A"});
  assert.deepEqual([q.version,q.errorCorrection,q.mask,q.diagnostics.encodingRecovered],[4,"H",mask,true]);
  await assert.rejects(generate(opts), {code:"CAPACITY_EXCEEDED"});
  await assert.rejects(generate({...opts,data:data+"é",imprint:"A"}), {code:"CAPACITY_EXCEEDED"});
}
