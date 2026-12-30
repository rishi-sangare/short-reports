// CHANGED FOR THIS STUDY. The original file posts to an OpenAI-style server with
// temperature 0 and seed 7 fixed. Here the call goes to a transport set by the
// harness, so that temperature and seed are settings of the outer runner.

export interface ChatMessage { role: "system" | "user" | "assistant"; content: string }
export interface ChatResult { content: string; promptTokens: number; completionTokens: number; ms: number; model: string }
export type Transport = (messages: ChatMessage[], maxTokens: number) => Promise<ChatResult>;

let transport: Transport | null = null;
export function setTransport(t: Transport) { transport = t; }

export async function chat(messages: ChatMessage[], opts: { maxTokens?: number; json?: boolean } = {}): Promise<ChatResult> {
  if (!transport) throw new Error("no LLM transport set");
  return transport(messages, opts.maxTokens ?? 200);
}
