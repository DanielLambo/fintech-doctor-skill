import { prisma } from "@/lib/db";
export async function GET() {
  const user = await prisma.user.findUnique({ where: { id: "me" } });
  return Response.json(user);
}
