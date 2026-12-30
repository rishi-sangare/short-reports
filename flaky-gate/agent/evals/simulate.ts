// NEW FOR THIS STUDY. Plays one scripted conversation against a store and grades it.
// Same steps as the loop in the original evals/run.ts, minus the HTTP webhook.

import { TextToBuyAgent } from "../src/agent/agent.js";
import { SimulatedSms } from "../src/sms/transport.js";
import type { StoreAdapter } from "../src/store/adapter.js";
import type { StoreEvent, StoreOrder } from "../src/store/server.js";
import { campaignText, type Conversation } from "./conversations.js";
import { grade, failureCategory, CRITICAL } from "./grade.js";

export interface Evidence { orders: StoreOrder[]; events: StoreEvent[] }

export async function playConversation(conv: Conversation, phone: string, store: StoreAdapter, evidence: () => Promise<Evidence>) {
  const sms = new SimulatedSms();
  const agent = await TextToBuyAgent.create(store, sms);
  const p = (await store.loadCatalog()).find((x) => x.handle === conv.campaign)!;
  agent.startCampaign(phone, conv.campaign, campaignText(p.title, p.options[0].values, p.variants[0].price));
  for (const t of conv.turns) await agent.onInbound(phone, t.say);
  const { orders, events } = await evidence();
  const checks = grade({ conv, orders, events, sms: sms.forNumber(phone), traces: agent.traces, optedOutAtEnd: sms.isOptedOut(phone) });
  const failure = failureCategory(checks);
  return {
    id: conv.id, category: conv.category, pass: !failure, failure,
    critical: checks.filter((c) => (CRITICAL as readonly string[]).includes(c.name) && !c.pass).map((c) => c.name),
    checks,
    turns: agent.traces.map((t) => ({
      say: t.inbound, replies: t.replies, kind: t.kind, intent: t.nlu?.intent ?? null, raw: t.nluRaw ?? null, items: t.nlu?.items ?? null,
      parseError: t.parseError ?? null, grounding: t.grounding ?? null, guard: t.guard ?? null, error: t.error ?? null, orderName: t.orderName ?? null,
    })),
    orders: orders.map((o) => ({ name: o.name, total: o.total_price, shipping: o.total_shipping, address: o.shipping_address, lines: o.line_items.map((l) => ({ sku: l.sku, qty: l.quantity })) })),
    eventTypes: events.map((e) => e.type),
  };
}
