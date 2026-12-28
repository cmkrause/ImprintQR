// Compare the originally installed reader with an isolated one-expression variant.
import {readFileSync} from "node:fs";
import {createRequire} from "node:module";
import {createInterface} from "node:readline";
const req=createRequire(new URL("../../build/compat/package.json",import.meta.url));
if (req("qrcode-reader/package.json").version !== "1.0.4") throw Error("Unexpected reader");
const original=req("qrcode-reader");
const source=readFileSync(req.resolve("qrcode-reader"),"utf8");
const needle="return new Array(errorLocator.getCoefficient(1));";
if (source.split(needle).length!==2) throw Error("Unexpected source");
const mod={exports:{}};
const changed=source.replace(needle,"return [errorLocator.getCoefficient(1)];");
new Function("module","exports",changed)(mod,mod.exports);
const log=console.log;
console.log=()=>{};
function read(Reader,n,img){
  const qr=new Reader();
  let value=null;
  qr.callback=(err,out)=>{if(!err)value=out?.result};
  try{qr.decode({width:n,height:n,data:new Uint8ClampedArray(Buffer.from(img,"base64"))});}
  catch{return null;}
  return value||null;
}
for await(const line of createInterface({input:process.stdin})){
  const [n,img,replay]=JSON.parse(line);
  log(JSON.stringify([replay?read(original,n,img):null,read(mod.exports,n,img)]));
}
