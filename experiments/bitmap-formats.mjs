// Run from the repository root. Requires X.Org bdftopcf 1.1 and Node.
import {readFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {gzipSync} from "node:zlib";
import assert from "node:assert/strict";
import {performance} from "node:perf_hooks";
const json=readFileSync("python/src/imprintqr/Tiny5.bitmap.json");
const {glyphs,version,formatVersion}=JSON.parse(json);
const source=readFileSync("assets/fonts/Tiny5/Tiny5.bdf","utf8").replaceAll("\r","");
const chars=source.split("STARTCHAR ");
const header=chars.shift();
const records=chars.filter(g=>!g.includes("ENCODING -1")).map((g,i)=>{
  assert.equal(Number(g.match(/ENCODING (\d+)/)[1]),glyphs[i][0]);
  return "STARTCHAR "+g.replace(/ENCODING \d+/,"ENCODING "+i).split("ENDFONT")[0];
});
const pcf=execFileSync("bdftopcf",["-p1","-M","-m"],{input:header+records.join("")+"ENDFONT\n"});
const prefix=Buffer.from("IQB\x01"+version+"\0");
const count=Buffer.alloc(4);
count.writeUInt32BE(glyphs.length);
const map=[],binary=[];
let last=0;
for(const [code,advance,w,x,y,...rows] of glyphs){
  let delta=code-last; last=code;
  assert(delta>=0);
  while(delta>=128){map.push((delta&127)|128);delta>>>=7;}
  map.push(delta);
  assert(w<32 && rows.length<16 && advance<32 && x>=-8 && x<8 && y>=-8 && y<8);
  binary.push(advance,w,rows.length,((x+8)<<4)|(y+8));
  let bits=0,n=0;
  for(const row of rows){
    bits=(bits<<w)|row;n+=w;
    while(n>=8){n-=8;binary.push((bits>>>n)&255);}
  }
  if(n) binary.push((bits<<(8-n))&255);
}
const index=Buffer.concat([prefix,count,Buffer.from(map)]);
const withPcf=Buffer.concat([index,pcf]);
const packed=Buffer.concat([index,Buffer.from(binary)]);
function decode(buf,isPcf){
  assert.equal(buf.toString("ascii",0,4),"IQB\x01");
  const end=buf.indexOf(0,4);
  const size=buf.readUInt32BE(end+1);
  let pos=end+5,code=0;
  const codes=Array.from({length:size},()=>{
    let shift=0;
    do {code+=(buf[pos]&127)<<shift;shift+=7;} while(buf[pos++]&128);
    return code;
  });
  if(isPcf){
    const table={};
    for(let i=0;i<buf.readUInt32LE(pos+4);i++){
      const entry=pos+8+16*i;
      table[buf.readUInt32LE(entry)]=pos+buf.readUInt32LE(entry+12);
    }
    const metrics=table[4], bitmap=table[8], encoding=table[32];
    assert.equal(buf.readUInt32LE(metrics),268);
    assert.equal(buf.readUInt32LE(bitmap),12);
    return codes.map((c,i)=>{
      const id=buf.readUInt16BE(encoding+14+2*i);
      const m=metrics+6+id*5,x=buf[m]-128,w=buf[m+1]-128-x;
      const h=buf[m+3]+buf[m+4]-256;
      const start=bitmap+24+4*codes.length+buf.readUInt32BE(bitmap+8+id*4);
      const rowBytes=Math.ceil(w/8);
      const rows=Array.from({length:h},(_,y)=>buf.readUIntBE(start+y*rowBytes,rowBytes) >>> (rowBytes*8-w));
      return [c,buf[m+2]-128,w,x,128-buf[m+4],...rows];
    });
  }
  return codes.map(c=>{
    const advance=buf[pos++],w=buf[pos++],h=buf[pos++],offset=buf[pos++];
    const result=[c,advance,w,(offset>>4)-8,(offset&15)-8];
    let bits=0,n=0;
    for(let i=0;i<h;i++){
      while(n<w){bits=(bits<<8)|buf[pos++];n+=8;}
      n-=w;result.push((bits>>>n)&((1<<w)-1));
    }
    return result;
  });
}
assert.equal(formatVersion,1);
console.log("PCF alone",pcf.length,"index",index.length);
for (const [name,buf,read] of [
  ["JSON",json,()=>JSON.parse(json).glyphs],
  ["PCF+map",withPcf,()=>decode(withPcf,true)],
  ["Binary",packed,()=>decode(packed,false)]
]){
  assert.deepEqual(read(),glyphs);
  const samples=[];
  for(let i=0;i<35;i++){
    const start=performance.now();
    read();
    if(i>=4) samples.push(performance.now()-start);
  }
  const gzip=b=>gzipSync(b,{level:9}).length;
  const literal=Buffer.from(JSON.stringify(buf.toString(name==="JSON"?"utf8":"base64")));
  console.log(name,buf.length,gzip(buf),literal.length,gzip(literal),samples.sort((a,b)=>a-b)[15].toFixed(3));
}
