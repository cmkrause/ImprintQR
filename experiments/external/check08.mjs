import {generate, load} from "imprintqr";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";

const cases = JSON.parse(readFileSync(process.argv[2]));
for (const [i, {options, id, art, expected}] of cases.entries()) {
  if (i % Number(process.argv[4] || 1) !== Number(process.argv[3] || 0)) continue;
  const start = performance.now();
  const q = await generate(options);
  const ms = performance.now() - start;
  const {pixels, moduleCount:n, diagnostics:d} = q;
  const side = n+8, rgb = Buffer.alloc(side*side*3,255);
  for (let y=0;y<n;y++) for (let x=0;x<n;x++) {
    const p = 4*(y*n+x);
    rgb.set(pixels.subarray(p,p+3),3*((y+4)*side+x+4));
  }
  const hash = createHash("sha256").update(rgb).digest("hex");
  if (expected) assert.equal(hash,expected,id);
  assert.equal(d.encodingRecovered,!!options.maxVersion,id);
  assert(d.minimumReserve>=1);
  if (options.maxVersion) {
    for (const file of [await q.toPNG(),Buffer.from(q.toSVG())]) {
      const reopened=await load(file);
      assert.equal(reopened.data,options.data);
      assert.deepEqual(reopened.pixels,pixels);
    }
  }
  console.log([id,art,options.maxVersion || 0,hash,q.version,q.errorCorrection,q.mask,
    d.minimumReserve,d.alignmentChanges,ms.toFixed(2)].join(","));
}
