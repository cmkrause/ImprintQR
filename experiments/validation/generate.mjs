import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { generate as current } from "imprintqr";
import { generate as legacy } from "../../build/hold/legacy.mjs";
const lines = readFileSync("experiments/resilience/holdout.jsonl", "utf8").trim().split("\n");
for (const line of lines) {
  const { id, kind, group, ...options } = JSON.parse(line);
  if (id % 3 !== Number(process.argv[2])) continue;
  for (const mode of id % 2 ? ["fast", "resilient", "legacy"] : ["legacy", "resilient", "fast"]) {
    const path = "build/hold/js-" + mode + "-" + id;
    if (existsSync(path + ".json")) continue;
    const start = performance.now();
    let q;
    try {
      q = await (mode === "legacy" ? legacy : current)({
        ...options,
        profile: mode === "resilient" ? mode : "fast",
      });
    } catch (e) {
      if (!["GENERATION", "CAPACITY_EXCEEDED"].includes(e.code)) throw e;
      writeFileSync(path + ".json", JSON.stringify({ error: e.message }));
      continue;
    }
    const info = {
      ms: Math.round(performance.now() - start),
      version: q.version,
      level: q.errorCorrection,
      mask: q.mask,
      margin: q.diagnostics.weakestMargin,
      words: q.diagnostics.damagedCodewords,
      errors: {},
    };
    writeFileSync(path + ".rgba", q.pixels);
    for (let scale = 16; scale > 0; scale--)
      for (const ext of ["png", "svg"]) {
        let data;
        try {
          data = ext === "png" ? await q.toPNG({ scale }) : q.toSVG({ scale });
        } catch (e) {
          if (e.code !== "GENERATION") throw e;
          info.errors[scale + ext] = e.message;
          continue;
        }
        writeFileSync(path + "-" + scale + "." + ext, data);
      }
    writeFileSync(path + ".json", JSON.stringify(info));
  }
}
