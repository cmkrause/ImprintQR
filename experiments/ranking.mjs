// Compare the shipping build against exhaustive scoring with the same sampler.
import {build} from "esbuild";
import {readFileSync} from "node:fs";
import {generate} from "imprintqr";
import assert from "node:assert/strict";
const source=readFileSync("javascript/src/index.ts","utf8");
const full=source.replace(/if \(score \+.*<= best\) break;/,"").replace("if (best === 21) break;","");
assert.ok(!full.includes("<= best") && !full.includes("best === 21"));
await build({stdin:{contents:full,loader:"ts",resolveDir:process.cwd()+"/javascript/src"},
  bundle:true,format:"esm",outfile:"build/exhaustive.mjs"});
const reference=await import("../build/exhaustive.mjs");
for(const mode of ["block","lines","outline"]) for(const text of ["LAB","MAP"]){
  const args={data:"https://example.org/field/27",imprint:text,colors:"#193555",background:mode};
  const start=performance.now();
  const result=await generate(args);
  const mid=performance.now();
  const expected=await reference.generate(args);
  assert.deepEqual(result.pixels,expected.pixels);
  console.log(mode,text,result.mask,Math.round(mid-start),Math.round(performance.now()-mid));
}
