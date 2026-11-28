export async function adjustBalance(userId: string, amountCents: number) {
  await db.transaction.create({ data: { userId, amountCents, currency: "EUR", iban: user.iban } });
}
const pi = await stripe.paymentIntents.create({ amount, currency: "eur", payment_method_options: { card: { request_three_d_secure: "none" } } });
