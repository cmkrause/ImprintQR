import {build} from "esbuild";
import {readFileSync,writeFileSync} from "node:fs";
import {gzipSync} from "node:zlib";
const versions=["2.003","3.003"];
const labels=["MENU","QR","GEOG 001","COS","CANVAS","JOIN","QUIZ","VIDEO","GEOG 003","IMPRINT|QR","ACCESS|C3","WIFI","LAB|03","CHECK IN","Q&A","JULY","Cafe","3:30"];
const engines=[];
for(const v of versions){
  const raw=readFileSync("build/"+v+".bdf","utf8");
  writeFileSync("build/base/src/font.ts","export default "+JSON.stringify(raw));
  const opts={entryPoints:["build/base/src/index.ts"],bundle:true,minify:true};
  await build({...opts,format:"iife",globalName:"ImprintQR",outfile:"build/"+v+".js"});
  const bytes=readFileSync("build/"+v+".js");
  console.log(v,bytes.length,gzipSync(bytes,{level:9}).length);
  await build({...opts,format:"esm",outfile:"build/"+v+".mjs"});
  engines.push(await import("../build/"+v+".mjs"));
}
for(const e of engines) await e.generate({data:"test",imprint:"A",profile:"fast"});
const cases=labels.map((label,i)=>({data:"https://example.org/course/"+i,imprint:label.split("|"),
  background:["block","lines","outline"][i%3],colors:"#0054a4"}));
writeFileSync("build/font-cases.json",JSON.stringify(cases));
for(const [i,c] of cases.entries()) for(const j of [i%2,1-i%2]){
  const start=performance.now();
  const q=await engines[j].generate(c);
  const ms=Math.round(performance.now()-start);
  writeFileSync("build/js-"+i+"-"+j+".json",JSON.stringify([q.version,q.errorCorrection,q.mask,ms,Buffer.from(q.pixels).toString("base64")]));
}
