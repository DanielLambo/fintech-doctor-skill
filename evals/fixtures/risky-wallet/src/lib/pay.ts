import Stripe from "stripe";
const stripe = new Stripe(process.env.STRIPE_KEY!);
export const charge = (cents: number, token: string) => stripe.charges.create({ amount: cents, currency: "usd", source: token });
