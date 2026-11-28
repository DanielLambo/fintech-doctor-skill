import { prisma } from "@/lib/db";
import { requireSession } from "@/lib/auth";
export async function POST(req: Request) {
  const session = await requireSession();
  const idem = req.headers.get("Idempotency-Key");
  const { toAccountId, amountCents } = await req.json();
  await prisma.$transaction(async (tx) => {
    await tx.ledgerEntry.createMany({ data: [
      { accountId: session.user.id, amountCents: -BigInt(amountCents), direction: "debit", journalId: idem! },
      { accountId: toAccountId, amountCents: BigInt(amountCents), direction: "credit", journalId: idem! },
    ]});
  }, { isolationLevel: "Serializable" });
  return Response.json({ ok: true });
}
