import { prisma } from "@/lib/db";
export async function POST(req: Request) {
  const { txId, userId } = await req.json();
  await prisma.dispute.create({ data: { txId, userId } });
  return Response.json({ ok: true });
}
