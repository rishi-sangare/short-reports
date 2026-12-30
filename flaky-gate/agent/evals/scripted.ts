// NEW FOR THIS STUDY. Plays a conversation with parses given in advance (no model).
import { MemoryStore } from "../src/store/memory.js";
import { setTransport } from "../src/llm/client.js";
import { playConversation, type Evidence } from "./simulate.js";
import type { Conversation } from "./conversations.js";
import type { StoreAdapter } from "../src/store/adapter.js";

/** outputs[i] answers the i-th message that reaches the model (byTurn=false) or the message with that text (byTurn=true). */
export async function playScripted(conv: Conversation, phone: string, outputs: (string | null)[], byTurn: boolean, store?: StoreAdapter, evidence?: () => Promise<Evidence>) {
  let k = 0;
  setTransport(async (messages) => {
    let content: string | null | undefined;
    if (byTurn) {
      const said = /\nShopper: "([\s\S]*)"$/.exec(messages[1].content)![1];
      let i = k; while (i < conv.turns.length && conv.turns[i].say !== said) i++;
      if (i >= conv.turns.length) throw new Error(`turn not found: ${said}`);
      k = i + 1; content = outputs[i];
    } else content = outputs[k++];
    if (content === null || content === undefined) throw new Error("no scripted output left");
    return { content, promptTokens: 0, completionTokens: 0, ms: 0, model: "scripted" };
  });
  if (store && evidence) return playConversation(conv, phone, store, evidence);
  const m = new MemoryStore();
  return playConversation(conv, phone, m, async () => ({ orders: m.orders, events: m.events }));
}
