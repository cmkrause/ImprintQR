// Run in a fresh Node process per build, format and size.
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
const [build,format,size]=process.argv.slice(2);
const base=build==="after"?".":"build/perf/"+build;
const {generate}=await import(pathToFileURL(resolve(base,"javascript/dist/index.js")));
const code=await generate({data:"https://example.org/menu",imprint:"MENU"});
const scale=Math.floor(Number(size)/(code.moduleCount+8));
const t=performance.now();
const file=format==="png"?await code.toPNG({scale}):code.toSVG({scale});
console.log(["node",build,format,scale*(code.moduleCount+8),Math.round(performance.now()-t),
  process.resourceUsage().maxRSS, file.length].join(","));
