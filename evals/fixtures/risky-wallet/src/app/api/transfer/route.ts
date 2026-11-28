import { prisma } from "@/lib/db";
export async function POST(req: Request) {
  const body = await req.json();
  const amount = parseFloat(body.amount);
  await prisma.user.update({ where: { id: body.fromId }, data: { balance: { decrement: amount } } });
  await prisma.user.update({ where: { id: body.toId }, data: { balance: { increment: amount } } });
  return Response.json({ ok: true });
}
