// Every generated conversation must pass when the model reads every message perfectly.
import { buildAll } from "../evals/generate.js";
import { playScripted } from "../evals/scripted.js";
let bad = 0, n = 0;
for (const [set, convs] of Object.entries(buildAll())) for (const c of convs) {
  n++;
  const r = await playScripted(c, c.phone, c.turns.map((t) => JSON.stringify(t.oracle)), true);
  if (!r.pass) { bad++; console.log(`FAIL ${c.id}: ${r.failure} ${r.checks.filter((x) => !x.pass).map((x) => x.detail).join("; ")}`); r.turns.forEach((t, i) => console.log(`   > ${t.say}  ${JSON.stringify(c.turns[i].oracle.items)}\n   < [${t.kind}] ${t.replies.join(" ")}`)); }
}
console.log(`${n - bad}/${n} pass with a perfect reader`);
process.exit(bad ? 1 : 0);
