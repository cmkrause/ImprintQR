const {PNG}=require("pngjs"), fs=require("node:fs"), jsQR=require("jsqr");
const expected=fs.readFileSync(0,"utf8");
for(let i=0;i<243;i++){
  const {width,height,data}=PNG.sync.read(fs.readFileSync(process.argv[2]+"/"+i+".png"));
  const r=jsQR(new Uint8ClampedArray(data),width,height,{inversionAttempts:"dontInvert"});
  process.stdout.write(!r?"0":r.data===expected?"1":"X");
}
