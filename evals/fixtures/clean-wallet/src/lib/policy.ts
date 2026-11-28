export const BLOCKED_STATES = ["NY"];
export const blocked_states = BLOCKED_STATES;
export function riskRating(app: { score: number }) { return app.score > 80 ? "high" : "standard"; }
export const retention = { kycDocsDays: 730 };
