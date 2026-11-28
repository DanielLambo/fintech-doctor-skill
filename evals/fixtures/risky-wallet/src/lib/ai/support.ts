import OpenAI from "openai";
const client = new OpenAI();
export async function answer(user: { dob: string; transactions: unknown[] }, q: string) {
  return client.chat.completions.create({
    model: "gpt-4o",
    messages: [{ role: "user", content: JSON.stringify({ dob: user.dob, transactions: user.transactions, q }) }],
  });
}
