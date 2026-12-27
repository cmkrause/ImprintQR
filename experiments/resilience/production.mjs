import { generate } from "imprintqr";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
mkdirSync("build/production", { recursive: true });
const cases = readFileSync(new URL("development.jsonl", import.meta.url), "utf8").trim().split("\n");
for (const line of cases) {
  const { id, group, kind, ...options } = JSON.parse(line);
  const q = await generate(options);
  const file = "build/production/js" + id;
  writeFileSync(file + ".json", JSON.stringify([q.version, q.errorCorrection, q.mask,
    q.diagnostics.weakestMargin, q.diagnostics.damagedCodewords]));
  writeFileSync(file + ".png", await q.toPNG());
  writeFileSync(file + ".svg", q.toSVG());
}
