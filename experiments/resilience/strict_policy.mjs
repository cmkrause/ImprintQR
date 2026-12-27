// Replay the measured rank-ordered candidates. No decoder results are inferred.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

function read(name) {
  const [header, ...lines] = readFileSync(new URL(name, import.meta.url), "utf8").trim().split("\n");
  const keys = header.split(",");
  return lines.map(line => {
    const values = line.split(",");
    assert.equal(values.length, keys.length);
    return Object.fromEntries(keys.map((key, i) => [key, values[i]]));
  });
}
function choose(candidates, reserve, cap, readers = ["zx", "js"]) {
  const match = candidates.find(r =>
    Number(r.growth) <= cap && Number(r.weakest) >= reserve &&
    readers.every(k => /^[01X]{2}1{8}$/.test(r[k])));
  if (!match) throw new RangeError("No verified symbol within limits");
  return match;
}
const rows = read("strict.csv");
const audit = read("strict-audit.csv");
const key = r => [r.id, r.version, r.ec, r.mask].join("/");
for (const limit of [0, 1, 2]) {
  const growth = [0, 0, 0, 0];
  let tinyMisses = 0;
  for (let i = 0; i < 216; i++) {
    const group = rows.filter(r => Number(r.id) === i);
    const best = choose(group, limit, 3);
    growth[Number(best.growth)]++;
    for (const k of ["zx", "js"]) assert.equal(choose(group, limit, 3, [k]), best);
    for (let cap = 0; cap < Number(best.growth); cap++)
      assert.throws(() => choose(group, limit, cap), RangeError);
    const extra = audit.find(r => key(r) === key(best));
    assert.equal(extra.zx + extra.js, "1".repeat(12));
    if (best.js[0] !== "1" || best.zx[0] !== "1") tinyMisses++;
    assert.equal(best.js[1] + best.zx[1], "11");
  }
  console.log({limit, growth, tinyMisses});
}
