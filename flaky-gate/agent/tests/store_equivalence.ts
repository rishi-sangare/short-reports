// The in-memory store must behave like the real pair (mock shop over HTTP + a real browser).
// Same scripted model outputs go through both; every reply, order, event and grade must match.
//   PW_CHANNEL=chrome tsx tests/store_equivalence.ts
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { buildAll } from "../evals/generate.js";
import { playScripted } from "../evals/scripted.js";
import { CONVERSATIONS, type Conversation } from "../evals/conversations.js";
import { startMockStore } from "../src/store/server.js";
import { PlaywrightStore } from "../src/store/adapter.js";

interface Case { name: string; conv: Conversation; phone: string; outputs: (string | null)[]; byTurn: boolean }
const cases: Case[] = [];
const dir = fileURLToPath(new URL("../original/", import.meta.url));
// 1. the 30 original conversations with the raw outputs of the six saved runs
for (const f of readdirSync(dir).filter((x) => x.endsWith(".json")).sort()) {
  const run = JSON.parse(readFileSync(dir + f, "utf8"));
  for (const [i, conv] of CONVERSATIONS.entries()) {
    const saved = run.conversations.find((c: { id: string }) => c.id === conv.id);
    cases.push({ name: `${f}/${conv.id}`, conv, phone: `+1555010${String(i + 1).padStart(4, "0")}`, outputs: saved.turns.map((t: { nluRaw: string | null }) => t.nluRaw), byTurn: true });
  }
}
// 2. all generated conversations: perfect parses, then parses damaged by fixed rules
const INT = ["add_item", "change_item", "remove_item", "ask_price", "ask_availability", "confirm", "decline", "other"];
for (const [set, convs] of Object.entries(buildAll())) for (const [i, c] of convs.entries()) {
  const good = c.turns.map((t) => t.oracle);
  cases.push({ name: `oracle/${c.id}`, conv: c, phone: c.phone, outputs: good.map((o) => JSON.stringify(o)), byTurn: true });
  if (set !== "main" || i % 2 === 0) {
    const broken = good.map((o, k) => {
      const m = (i * 7 + k * 3) % 6;
      if (m === 0) return { ...o, intent: INT[(i + k) % INT.length] };
      if (m === 1) return { ...o, items: o.items.map((x) => ({ ...x, size: null })) };
      if (m === 2) return { ...o, items: [...o.items, { product: "tote", color: "black", size: null, qty: 9 }] };
      if (m === 3) return { ...o, items: o.items.map((x) => ({ ...x, qty: 12 })) };
      if (m === 4 && o.address) return { ...o, address: { ...o.address, address1: ` ${o.address.address1}  rear\n`, province: null } };
      return o;
    });
    cases.push({ name: `damaged/${c.id}`, conv: c, phone: c.phone, outputs: broken.map((o) => JSON.stringify(o)), byTurn: true });
  }
}
const PORT = 18597;
const shop = await startMockStore(PORT);
const browser = new PlaywrightStore("mock", shop.url);
const clean = (r: Awaited<ReturnType<typeof playScripted>>) => JSON.stringify({ ...r, turns: r.turns.map((t) => ({ ...t, error: t.error ? "error" : null })) });
let same = 0, savedSame = 0, savedN = 0; const diffs: string[] = [];
const counts: Record<string, number> = {};
try {
  for (const [i, c] of cases.entries()) {
    const mem = await playScripted(c.conv, c.phone, c.outputs, c.byTurn);
    shop.reset();
    const real = await playScripted(c.conv, c.phone, c.outputs, c.byTurn, browser, async () => ({ orders: shop.orders(), events: shop.events() }));
    await browser.discard(c.phone);
    if (clean(mem) === clean(real)) same++; else diffs.push(`${c.name}\n  memory ${clean(mem)}\n  real   ${clean(real)}`);
    for (const t of mem.turns) counts[t.kind] = (counts[t.kind] ?? 0) + 1;
    if (c.name.startsWith("06-")) { // the last saved run used this exact agent logic: grade must match the saved grade
      const s = JSON.parse(readFileSync(dir + c.name.split("/")[0], "utf8")).conversations.find((x: { id: string }) => x.id === c.conv.id);
      savedN++; if (s.pass === mem.pass && JSON.stringify(s.orders.map((o: { lines: string[]; total: string; zip: string }) => [o.lines, o.total, o.zip])) === JSON.stringify(mem.orders.map((o) => [o.lines.map((l) => `${l.sku}x${l.qty}`), o.total, o.address.zip])) && JSON.stringify(s.turns.map((t: { replies: string[] }) => t.replies)) === JSON.stringify(mem.turns.map((t) => t.replies))) savedSame++; else diffs.push(`saved run differs: ${c.name}`);
    }
    if ((i + 1) % 50 === 0) console.log(`${i + 1}/${cases.length}, same ${same}`);
  }
} finally { await browser.close(); await shop.close(); }
const summary = { cases: cases.length, same, savedRun06: { n: savedN, same: savedSame }, replyKindsSeen: counts, groups: { savedRuns: cases.filter((c) => /^\d\d-/.test(c.name)).length, oracle: cases.filter((c) => c.name.startsWith("oracle")).length, damaged: cases.filter((c) => c.name.startsWith("damaged")).length } };
writeFileSync(new URL("../../data/store_equivalence.json", import.meta.url), JSON.stringify(summary, null, 1) + "\n");
console.log(summary); for (const d of diffs.slice(0, 8)) console.log("DIFF", d.slice(0, 3000));
process.exit(diffs.length ? 1 : 0);
