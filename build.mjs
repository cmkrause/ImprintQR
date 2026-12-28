import { createHash } from "node:crypto";
import {eciPlugin} from "./tools/eci.mjs";
import {applyNotices} from "./tools/notices.mjs";
import { build } from "esbuild";
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
const assets = "python/src/imprintqr/";
execFileSync(process.execPath, ["tools/font.mjs"], {stdio:"inherit"});
const font=readFileSync(assets+"Tiny5.bitmap.json","utf8");
writeFileSync("javascript/src/font.ts",
  "export const fontVersion = "+JSON.stringify(JSON.parse(font).version)+"; const data:string = "+JSON.stringify(font)+"; export default data;");
const compile = (...args) => execFileSync(process.execPath, ["node_modules/typescript/bin/tsc","--target","es2022","--module","esnext","--moduleResolution","bundler","--strict","--skipLibCheck", ...args], {stdio:"inherit"});
compile("--declaration","--emitDeclarationOnly","--outDir","javascript/dist","javascript/src/index.ts");
const bundle = {plugins:[eciPlugin()],entryPoints:["javascript/src/index.ts"], bundle:true, minify:true};
const library = await build({...bundle,metafile:true,format:"esm",outfile:"javascript/dist/index.js"});
await build({...bundle,format:"iife",globalName:"ImprintQR",outfile:"javascript/dist/imprintqr.min.js"});
compile("--noEmit","--resolveJsonModule","--jsx","react-jsx","website/main.tsx","website/worker.ts");
mkdirSync("dist",{recursive:true});
const site = await build({metafile:true,entryPoints:["website/main.tsx","website/worker.ts"],bundle:true,minify:true,jsx:"automatic",outdir:"dist"});
copyFileSync("website/favicon.svg","dist/favicon.svg");
copyFileSync("website/logo.svg","dist/logo.svg");
for (const dir of ["dist","javascript/dist"]) copyFileSync(assets+"Tiny5-OFL.txt",dir+"/Tiny5-OFL.txt");

applyNotices("javascript/dist",["index.js","imprintqr.min.js"],Object.keys(library.metafile.inputs));
applyNotices("dist",["main.js","worker.js"],Object.keys(site.metafile.inputs),true);
execFileSync(process.execPath,["tools/notices.mjs","--check"],{stdio:"inherit"});

// Version the URLs after adding notices so browsers fetch changed assets on deployment.
function assetUrl(name) {
  const hash = createHash("sha256").update(readFileSync("dist/" + name)).digest("hex").slice(0, 16);
  return name + "?v=" + hash;
}
writeFileSync("dist/index.html", readFileSync("website/index.html","utf8")
  .replace("./main.tsx", "./" + assetUrl("main.js"))
  .replace("<head>", '<head><meta name="studio-worker" content="./' + assetUrl("worker.js") + '">')
  .replace("favicon.svg", assetUrl("favicon.svg"))
  .replace("</head>", `<link rel="stylesheet" href="./${assetUrl("main.css")}"></head>`));

await import("./website/resources.mjs");
