// Every channel (in-app, chat, email) creates a dispute with a Reg E deadline and provisional credit.
export function dueDate(noticeAt: Date) { return addBusinessDays(noticeAt, 10); }
declare function addBusinessDays(d: Date, n: number): Date;
