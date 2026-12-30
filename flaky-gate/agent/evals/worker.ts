// NEW FOR THIS STUDY. JSON lines on stdin and stdout. The Python runner owns the model.
//   in : {op:"conv", conv, phone, system, ground}
//   out: {op:"llm", system, user, maxTokens}     in: {op:"llm_result", content, ...}
//   out: {op:"result", result}  or  {op:"error", error}
import { createInterface } from "node:readline";
import { MemoryStore } from "../src/store/memory.js";
import { setTransport } from "../src/llm/client.js";
import { setSystemPrompt } from "../src/agent/prompt.js";
import { setGrounding } from "../src/agent/ground.js";
import { playConversation } from "./simulate.js";

const lines = createInterface({ input: process.stdin })[Symbol.asyncIterator]();
const read = async () => { const r = await lines.next(); return r.done ? null : JSON.parse(r.value); };
const write = (o: unknown) => process.stdout.write(JSON.stringify(o) + "\n");

let llmFailure: string | null = null;
setTransport(async (messages, maxTokens) => {
  write({ op: "llm", system: messages[0].content, user: messages[1].content, maxTokens });
  const r = await read();
  if (!r || r.op !== "llm_result") { llmFailure = "runner did not answer"; throw new Error(llmFailure); }
  return r;
});

for (let m = await read(); m; m = await read()) {
  try {
    setSystemPrompt(m.system); setGrounding(m.ground !== false); llmFailure = null;
    const store = new MemoryStore();
    const result = await playConversation(m.conv, m.phone, store, async () => ({ orders: store.orders, events: store.events }));
    if (llmFailure) throw new Error(llmFailure);
    write({ op: "result", result });
  } catch (e) { write({ op: "error", error: String(e) }); }
}
