// Compare the upstream bitmap reader from the baseline with the packed runtime.
import {build} from "esbuild";
import {readFileSync,writeFileSync} from "node:fs";
import {gzipSync} from "node:zlib";
import assert from "node:assert/strict";
for (const version of ["2.003","3.003","packed"]) {
  const file = version==="packed" ? "javascript/dist/imprintqr.min.js" : "build/"+version+".js";
  const raw = readFileSync(file);
  console.log(version,raw.length,gzipSync(raw,{level:9}).length);
}
const tables=[];
for (const dir of ["build/base/src","javascript/src"]) {
  const code=readFileSync(dir+"/index.ts","utf8")+"\nexport { loadTiny5 };";
  const outfile="build/table"+tables.length+".mjs";
  await build({stdin:{contents:code,resolveDir:process.cwd()+"/"+dir,loader:"ts"},bundle:true,format:"esm",outfile});
  const font=await (await import("../"+outfile)).loadTiny5();
  tables.push(font);
}
assert.deepEqual(tables[0],tables[1]);
console.log("JavaScript glyphs matched:", tables[1].size);
