// NEW FOR THIS STUDY. The same shop as server.ts + adapter.ts, without HTTP or a
// browser. Cart, stock, shipping, checkout and order rules are copied from
// server.ts. tests/store_equivalence.ts compares it with the real pair.

import { buildCatalog, FREE_SHIPPING_OVER, SHIPPING_FLAT, type ShopifyProduct, type ShopifyVariant } from "./catalog.js";
import { CartError, type CheckoutLine, type CheckoutQuote, type PlaceResult, type StoreAdapter } from "./adapter.js";
import type { StoreEvent, StoreOrder } from "./server.js";
import type { Customer } from "../customers.js";

const money = (cents: number) => (cents / 100).toFixed(2);
const toCents = (s: string) => Math.round(parseFloat(s) * 100);
// what a page does to text: inputs drop line breaks, innerText collapses spaces
const field = (s: string) => s.replace(/[\r\n]/g, "");
const shown = (s: string) => s.replace(/\s+/g, " ").trim();

interface Checkout { lines: { variant_id: number; quantity: number }[]; customer: Customer }

export class MemoryStore implements StoreAdapter {
  kind = "mock" as const;
  baseUrl = "memory";
  private catalog = buildCatalog();
  private byVariant = new Map<number, { p: ShopifyProduct; v: ShopifyVariant }>();
  private checkouts = new Map<string, Checkout>();
  private nextOrder = 1001;
  readonly orders: StoreOrder[] = [];
  readonly events: StoreEvent[] = [];

  constructor() { for (const p of this.catalog.products) for (const v of p.variants) this.byVariant.set(v.id, { p, v }); }

  async loadCatalog() { return JSON.parse(JSON.stringify(this.catalog.products)) as ShopifyProduct[]; }
  async discard(key: string) { this.checkouts.delete(key); }
  async close() {}

  private log(type: string, phone?: string) { this.events.push({ at: "", type, phone }); }
  private totals(lines: Checkout["lines"]) {
    const subtotal = lines.reduce((s, l) => s + toCents(this.byVariant.get(l.variant_id)!.v.price) * l.quantity, 0);
    const shipping = subtotal === 0 || subtotal >= FREE_SHIPPING_OVER * 100 ? 0 : SHIPPING_FLAT * 100;
    return { subtotal, shipping, total: subtotal + shipping };
  }

  async prepareCheckout(key: string, want: CheckoutLine[], c: Customer): Promise<CheckoutQuote> {
    await this.discard(key);
    const lines: Checkout["lines"] = [];
    for (const l of want) {
      const { p, v } = this.byVariant.get(l.variantId)!;
      const stock = this.catalog.inventory.get(l.variantId) ?? 0;
      const existing = lines.find((x) => x.variant_id === l.variantId);
      const total = (existing?.quantity ?? 0) + l.qty;
      if (stock <= 0) throw new CartError(`${p.title} - ${v.title} is sold out.`);
      if (total > stock) throw new CartError(`You can only add ${stock} of ${p.title} - ${v.title} to the cart.`);
      if (existing) existing.quantity = total; else lines.push({ variant_id: l.variantId, quantity: l.qty });
    }
    // the real checkout page never opens for an empty cart; the browser times out and the agent says sorry
    if (!lines.length) throw new Error("timeout waiting for checkout (empty cart)");
    this.log("checkout_created");
    const a = c.address;
    const need: [string, string][] = [["email", c.email], ["phone", c.phone], ["firstName", c.firstName], ["lastName", c.lastName], ["address1", a.address1], ["city", a.city], ["province", a.province], ["zip", a.zip], ["country", a.country]];
    const missing = need.filter(([, v]) => !field(v ?? "").trim()).map(([k]) => k);
    if (missing.length) throw new CartError(`Missing: ${missing.join(", ")}`);
    this.checkouts.set(key, { lines, customer: c });
    this.log("checkout_payment_viewed", c.phone);
    const t = this.totals(lines);
    return {
      subtotal: money(t.subtotal), shipping: money(t.shipping), total: money(t.total),
      shipTo: shown(`${c.firstName} ${c.lastName}, ${field(a.address1)}${a.address2 ? " " + field(a.address2) : ""}, ${field(a.city)} ${field(a.province)} ${field(a.zip)}`),
      lines: lines.map((l) => ({ sku: this.byVariant.get(l.variant_id)!.v.sku, qty: l.quantity })),
    };
  }

  async placeOrder(key: string): Promise<PlaceResult> {
    const co = this.checkouts.get(key);
    if (!co) return { ok: false, error: "no open checkout" };
    for (const l of co.lines) if ((this.catalog.inventory.get(l.variant_id) ?? 0) < l.quantity) return { ok: false, error: "Some items are no longer available." };
    for (const l of co.lines) this.catalog.inventory.set(l.variant_id, this.catalog.inventory.get(l.variant_id)! - l.quantity);
    const t = this.totals(co.lines), c = co.customer, a = c.address, id = this.nextOrder++;
    this.orders.push({
      id, name: `#${id}`, created_at: "", phone: c.phone, email: c.email,
      line_items: co.lines.map((l) => { const { p, v } = this.byVariant.get(l.variant_id)!; return { variant_id: v.id, sku: v.sku, title: p.title, variant_title: v.title, quantity: l.quantity, price: v.price }; }),
      subtotal_price: money(t.subtotal), total_shipping: money(t.shipping), total_price: money(t.total),
      shipping_address: { first_name: c.firstName, last_name: c.lastName, address1: field(a.address1), address2: field(a.address2 ?? ""), city: field(a.city), province: field(a.province), zip: field(a.zip), country: a.country },
      gateway: "bogus", financial_status: "paid",
    });
    this.log("order_created", c.phone);
    await this.discard(key);
    return { ok: true, orderName: `#${id}` };
  }
}
