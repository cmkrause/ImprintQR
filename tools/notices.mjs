import { readFileSync, writeFileSync, existsSync } from "node:fs";
import assert from "node:assert/strict";
const read = (path) => readFileSync(path, "utf8").replaceAll("\r\n", "\n").trim();
const mit = read("LICENSE");
const font = read("assets/fonts/Tiny5/OFL.txt");
const registry = {
  qrcode: ["license", "MIT", "Copyright (c) 2011 Ryan Day\nCopyright (c) 2009 Kazuhiko Arase"],
  dijkstrajs: ["LICENSE.md", "MIT"],
  jsqr: ["LICENSE", "Apache-2.0", "jsQR bundled and minified by ImprintQR."],
  react: ["LICENSE", "MIT"],
  "react-dom": ["LICENSE", "MIT"],
  scheduler: ["LICENSE", "MIT"],
};
function notice(name) {
  const [filename, license, extra = ""] = registry[name];
  const dir = "node_modules/" + name + "/";
  const pkg = JSON.parse(read(dir + "package.json"));
  assert.equal(pkg.license, license, "Review changed license for " + name);
  const parts = [name + " " + pkg.version + " (" + license + ")", extra, read(dir + filename)];
  for (const path of ["NOTICE", "NOTICE.txt", "NOTICE.md"])
    if (existsSync(dir + path)) parts.push(read(dir + path));
  return parts.filter(Boolean).join("\n");
}

export function applyNotices(dir, scripts, inputs, studio = false) {
  const names = Object.keys(registry).slice(0, studio ? 6 : 3);
  for (const path of inputs) {
    const dep = path.replaceAll("\\", "/").split("node_modules/").at(-1).split("/")[0];
    if (path.includes("node_modules") && !names.includes(dep)) throw Error("Review dependency: " + path);
  }
  const notices = [
    "ImprintQR",
    mit,
    "Tiny5 bitmap and ImprintQR format conversion",
    font,
    ...names.map(notice),
  ].join("\n\n");
  assert(!notices.includes("*/"));
  writeFileSync(dir + "/LICENSE", mit + "\n");
  writeFileSync(dir + "/THIRD_PARTY_NOTICES.txt", notices + "\n");
  for (const file of scripts) {
    const path = dir + "/" + file;
    writeFileSync(path, "/*!\n" + notices + "\n*/\n" + readFileSync(path, "utf8"));
  }
}

if (process.argv[2] === "--check") {
  for (const path of ["python/LICENSE", "javascript/LICENSE", "javascript/dist/LICENSE", "dist/LICENSE"])
    assert.equal(read(path), mit);
  assert.match(mit, /Copyright \(c\) 2026 Christopher Krause/);
  for (const dir of ["javascript/dist", "dist"]) {
    const studio = dir === "dist";
    assert.equal(read(dir + "/Tiny5-OFL.txt"), font);
    const notices = read(dir + "/THIRD_PARTY_NOTICES.txt");
    for (const text of [
      mit,
      font,
      "Kazuhiko Arase",
      "Wyatt Baldwin",
      "2012 Ryan Day",
      "Apache License",
      ...Object.keys(registry)
        .slice(0, studio ? 6 : 3)
        .map(notice),
    ])
      assert(notices.includes(text));
    for (const file of studio ? ["main.js", "worker.js"] : ["index.js", "imprintqr.min.js"])
      assert(read(dir + "/" + file).startsWith("/*!\n" + notices + "\n*/"));
  }
  console.log("Distribution notices verified");
}
