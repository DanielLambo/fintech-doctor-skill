import Anthropic from "@anthropic-ai/sdk";
import { redact } from "@/lib/redact";
const client = new Anthropic();
export async function answer(question: string) {
  return client.messages.create({ model: "claude", max_tokens: 400, messages: [{ role: "user", content: redact(question) }] });
}
