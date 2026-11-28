# Pre-mortem mode

Run this when the user says "pre-mortem", "premortem", "run the pre-mortem", or invokes the skill with `premortem`. It can run with or without a codebase. With a codebase, do a normal scan first and pre-fill the answers you can prove; without one, it's an interview.

The method comes from psychologist Gary Klein ("Performing a Project Premortem", *Harvard Business Review*, September 2007): assume the project has already failed and work out why. It builds on Mitchell, Russo and Pennington (1989), who found that imagining an outcome had already happened increased the number of reasons people generated for it by about 30%. Say "more reasons", not "more accurate".

## Rules

1. Frame: "It's 18 months from now, and your company is the case study."
2. Each question takes only three answers: **YES** (and here's the evidence), **NO**, or **DON'T KNOW**. Don't know counts as no.
3. A YES needs evidence: a file:line from the scan, a document the user names, or a named person. "Yeah, we're good" is not evidence; mark it DON'T KNOW and say what would count.
4. Ask the questions in one batch (AskUserQuestion if available, max 4 per call, so use several calls; otherwise a numbered list). Pre-fill any answer the scan already proves, and show the evidence instead of asking.
5. Never invent an answer for the user.

## The ten questions

| # | Question | Evidence that counts | Checks |
|---|---|---|---|
| 1 | Could we prove right now that every customer's balance matches our bank's records? | Yesterday's reconciliation and its open mismatches | FD-01, FD-02 |
| 2 | Which line of our marketing would a regulator read aloud first? | The data behind that claim | FD-03, FD-10, FD-15, FD-33, FD-59 |
| 3 | If our sponsor bank got a consent order tomorrow, what breaks? | An exit plan with a date on it | FD-12, FD-13 |
| 4 | Does our alert backlog grow when signups double? | Alerts per analyst, month by month | FD-06, FD-07, FD-08 |
| 5 | When a customer says "I didn't make this payment," which system starts the clock? | The oldest open dispute | FD-04, FD-05 |
| 6 | Who could export customer data yesterday, and would we know if they had? | The access log | FD-20, FD-22, FD-34, FD-38 |
| 7 | Are we live in any state without our own license or a bank's cover? | A state-by-state map | FD-09 |
| 8 | Could we explain any automated decision in plain words to the person it affected? | Last week's decline reasons | FD-25, FD-26 |
| 9 | If we shut down tomorrow, how does every customer get their money back? | A wind-down plan and its owner | FD-31 |
| 10 | Whose job is it to notice when two of our systems disagree? | A name | FD-02, FD-32 |

## Scoring

Count NO + DON'T KNOW.

- **0–2:** ahead of most of the industry. Close them this quarter.
- **3–5:** launch risk. Put a name and a date next to each one.
- **6 or more:** stop shipping features until you're under three.

## Output

Render inside a ```text block with the same `||` spine as the main report:

```text
||==========================================================================
||
||    🩺  F I N T E C H   D O C T O R          ·  P R E - M O R T E M
||        by BLAZE
||
||    Patient   ::  <project name>
||    Score     ::  ▓▓ <n> / 10 open ▓▓  <tier sentence from Scoring>
||
||==========================================================================
||
||    ✔  1  Balances match the bank          evidence: <file:line or doc>
||    ✘  2  Marketing claims                 → FD-03 · no data behind "up to $500"
||    ?  3  Sponsor-bank exit plan           → FD-12 · don't know = no
||    ...
||
||==========================================================================
||  💊 NEXT                                   one owner and one date each
||==========================================================================
||
||      1. <action>                               owner: ____   due: ____
||
||==========================================================================
```

Use `✔` for YES with evidence, `✘` for NO, `?` for DON'T KNOW. After the block, outside it: `Want me to run the full doctor on the open ones?`
