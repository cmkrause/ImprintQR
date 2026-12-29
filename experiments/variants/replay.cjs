const fs = require("node:fs"), {PNG} = require("pngjs"), jsQR = require("jsqr");
const QR = require('qrcode'), crypto = require('node:crypto');
const urls = Object.fromEntries(fs.readFileSync("inputs.csv","utf8").trimEnd().split(/\r?\n/).map(row=>{
  const [id,source,...s] = row.split(","); return [id, s.join(",").replace(/^"(.*)"$/, "$1").replaceAll('""','"')];
}));
if (process.argv[2]==="extra") {
  console.log("id,art,reads");
  for(const dir of fs.readdirSync("extra").sort()){
    const [id,art]=dir.split("-");
    const reads=[3,4,5,6,8,10,12,16].map(j=>{
      const {data,width,height}=PNG.sync.read(fs.readFileSync("extra/"+dir+"/"+j+".png"));
      const r=jsQR(new Uint8ClampedArray(data),width,height,{inversionAttempts:"dontInvert"});
      return !r?"0":r.data===urls[id]?"1":"X";
    });
    console.log([id,art,reads.join("")].join(","));
  }
} else
if (process.argv[2]==="parity"){
  for (const line of fs.readFileSync('streams.jsonl','utf8').trimEnd().split('\n')) {
    const [id,art,v,ec,mask,segs,digest] = JSON.parse(line);
    const data=segs.map(([mode,data])=>({mode:({1:'numeric',2:'alphanumeric',4:'byte'})[mode],data}));
    const q=QR.create(data,{version:v,errorCorrectionLevel:ec,maskPattern:mask});
    if (data.map(x=>x.data).join("")!==urls[id] || crypto.createHash('sha256').update(q.modules.data).digest('hex')!==digest) throw Error(id);
  }
  console.log("Raw matrix parity OK");
} else {
  console.log("id,art,name,clean,w144,w192,p3");
  for (const dir of fs.readdirSync('frames').sort()) {
    const [id,art,name]=dir.split('-');
    const reads=[0,1,2,3].map(j=>{
      const {data,width,height}=PNG.sync.read(fs.readFileSync("frames/"+dir+"/"+j+".png"));
      const r=jsQR(new Uint8ClampedArray(data),width,height,{inversionAttempts:"dontInvert"});
      return !r?'0':r.data===urls[id]?'1':'X';
    });
    console.log([id,art,name,...reads].join(','));
  }
}
