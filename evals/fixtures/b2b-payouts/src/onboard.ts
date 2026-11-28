export async function createBusiness(input: { companyName: string; ein: string }) {
  return db.business.create({ data: { company_name: input.companyName, ein: input.ein } });
}
export async function updatePayoutAccount(userId: string, routing: string, account: string) {
  await db.payoutDestination.update({ where: { userId }, data: { routing, account } });
  await db.auditLog.update({ where: { userId }, data: { note: "changed" } });
}
export async function sendPayout(userId: string, amountCents: number) {
  await plaidClient.transferCreate({ access_token: token, amount: amountCents });
}
