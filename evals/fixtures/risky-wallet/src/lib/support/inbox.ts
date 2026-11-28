export async function handleSupportEmail(msg: { body: string; ticketId: string }) {
  // Customers write things like "I didn't make this payment" here.
  await closeTicket(msg.ticketId, "We've noted your message.");
}
declare function closeTicket(id: string, reply: string): Promise<void>;
