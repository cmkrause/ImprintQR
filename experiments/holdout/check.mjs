// Pass absolute path to built 0.7 checkout, optional shard index and count.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import * as current from 'imprintqr';
const old = await import(pathToFileURL(process.argv[2]+'/javascript/dist/index.js'));
const rows = readFileSync(new URL('sample.csv',import.meta.url),'utf8').trim().split('\n').slice(1);
assert.equal(rows.length,600);
async function attempt(lib,opts){
  try {return await lib.generate(opts);}
  catch(e){if(!['CAPACITY_EXCEEDED','GENERATION'].includes(e.code)) throw e;}
}
for(const line of rows){
  const [id,,,data,imprint,background,colors,,cap] = line.split(',');
  if(+id%Number(process.argv[4]||1)!==Number(process.argv[3]||0))continue;
  const opts={data,imprint,background,colors,maxVersion:+cap};
  const a=await attempt(old,opts), b=await attempt(current,opts);
  if(a){
    assert.equal(a.algorithmVersion,'0.7');
    assert(b,id);
    assert.deepEqual(b.pixels,a.pixels);
  }
  const status=a?'retained':b?'recovered':'rejected';
  let hash='';
  if(b){
    assert.equal(b.algorithmVersion,'0.8');
    assert.equal(b.diagnostics.encodingRecovered,!a);
    assert(b.diagnostics.minimumReserve>=1);
    const {pixels,moduleCount:n}=b;
    const side=4*(n+8),rgb=Buffer.alloc(3*side*side,255);
    for(let y=0;y<4*n;y++) for(let x=0;x<4*n;x++){
      const p=4*((y>>2)*n+(x>>2));
      rgb.set(pixels.subarray(p,p+3),3*((y+16)*side+x+16));
    }
    hash=createHash('sha256').update(rgb).digest('hex');
    if(!a) for(const file of [await b.toPNG(),Buffer.from(b.toSVG())]){
      const re=await current.load(file);
      assert.equal(re.data,data);
      assert.deepEqual(re.pixels,pixels);
    }
  }
  console.log([id,status,hash].join(','));
}
