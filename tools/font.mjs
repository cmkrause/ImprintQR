// Reproducible Tiny5 conversion. Only --update contacts the upstream project.
import {readFileSync, writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const dir="assets/fonts/Tiny5/", pkg="python/src/imprintqr/";
const digest=b=>createHash("sha256").update(b).digest("hex");
const [mode,revision]=process.argv.slice(2);
const update=mode==="--update";
if(update) assert.match(revision??"",/^[a-f0-9]{40}$/);
async function asset(local,remote){
  if(!update) return readFileSync(dir+local);
  const r=await fetch("https://raw.githubusercontent.com/Gissio/font_Tiny5/"+revision+"/"+remote);
  if(!r.ok) throw Error(r.statusText);
  return Buffer.from(await r.arrayBuffer());
}
const bdf=await asset("Tiny5.bdf","fonts/bdf/Tiny5.bdf");
const license=await asset("OFL.txt","OFL.txt");
assert.match(license.toString(),/SIL OPEN FONT LICENSE Version 1.1/);
const source=bdf.toString();
const version=source.match(/^FONT_VERSION "([0-9.]+)"/m)[1];
const rows=new Map();
for(const glyph of source.split(/^STARTCHAR /m).slice(1)){
  const fields=name=>glyph.match(new RegExp("^"+name+" (.+)$","m"))[1].split(/\s+/).map(Number);
  const [code]=fields("ENCODING");
  if(code<0) continue;
  const [w,h,x,y]=fields("BBX"),[advance]=fields("DWIDTH");
  const bits=glyph.split(/BITMAP\r?\n/)[1].split("ENDCHAR")[0].trim().split(/\s+/).filter(Boolean);
  assert.equal(bits.length,h);
  assert(!rows.has(code)&&w<=24&&code<=0x10ffff);
  const data=bits.map(hex=>{
    assert(/^[0-9a-f]+$/i.test(hex)&&hex.length*4>=w);
    return parseInt(hex,16) >>> (hex.length*4-w);
  });
  rows.set(code,[code,advance,w,x,y,...data]);
}
assert.equal(rows.size,Number(source.match(/^CHARS (\d+)/m)[1]));
const json=o=>JSON.stringify(o,null,2)+"\n";
const pin={revision:revision??JSON.parse(readFileSync(dir+"pin.json")).revision,
  version,characters:rows.size,bdfSHA256:digest(bdf),licenseSHA256:digest(license)};
const packed=JSON.stringify({formatVersion:1,version,glyphs:Array.from(rows.values())})+"\n";
const files={"Tiny5.bitmap.json":packed,"Tiny5-OFL.txt":license.toString()};
if(update||mode==="--local"){
  assert.match(revision??"",/^[a-f0-9]{40}$/);
  if(update){
    writeFileSync(dir+"Tiny5.bdf",bdf);
    writeFileSync(dir+"OFL.txt",license);
  }
  writeFileSync(dir+"pin.json",json(pin));
  for(const [path,value] of Object.entries(files)) writeFileSync(pkg+path,value);
}else{
  assert.deepEqual(JSON.parse(readFileSync(dir+"pin.json")),pin);
  for(const [path,value] of Object.entries(files))
    if(readFileSync(pkg+path,"utf8").replaceAll("\r\n","\n")!==value.replaceAll("\r\n","\n"))
      throw Error("Stale generated file: "+path);
}
console.log("Tiny5",version,rows.size,"characters,",packed.length,"bytes");
