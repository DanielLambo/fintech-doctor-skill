# Fintech Doctor Lite · by Blaze

Fintech Doctor Lite helps Claude review fintech code for US and EU compliance risks. Claude reads your repository, checks it against a catalog of 72 checks plus health and EU modules, and reports each verified finding with a file and line, the regulation behind it and a suggested fix.

This is the **text-only edition**. It contains instructions and reference documents. It ships no scripts, hooks or servers, and it makes no network calls of its own.

## Use it

Open your fintech project and ask Claude:

- **Run the doctor** for a graded review
- **Full report** for every verified finding
- **How do I fix #2** for the steps on one finding
- **Premortem** for ten questions on how the company could fail
- **Evidence pack** for a sponsor-bank evidence index and policy drafts

It asks a few questions first: whether real money moves, whether you hold real personal data, whether you're live, and which markets you serve.

## Lite or full

| | Lite | Full |
|---|---|---|
| Compliance checks, fix recipes, premortem | Yes | Yes |
| Finding risks | Claude searches the code | A local scanner finds leads and Claude verifies them |
| Web dashboard, exam history, accepted-risk log | No | Yes |
| Evidence and questionnaires | Drafted in chat | Exported as files |

Because Claude does the searching, results can vary between runs and large repositories take longer. For those, narrow the review to the folder that moves money.

The full edition is at [DanielLambo/fintech-doctor-skill](https://github.com/DanielLambo/fintech-doctor-skill). Install one edition, not both.

## Privacy

The skill reads your project through Claude, under your own Claude account's terms and data settings. It adds no other recipient, has no telemetry, and tells Claude never to repeat secrets or personal data in a report. It doesn't edit your project unless you ask for a specific fix.

[Privacy Policy](https://github.com/DanielLambo/fintech-doctor-skill/blob/directory-lite/lite/PRIVACY.md)

## Limits

This is engineering triage, not legal advice, and a clean review doesn't mean you're compliant. Have a qualified lawyer review any compliance decision.

## License

Free to use under the Fintech Doctor by Blaze Free Use License. See `LICENSE`, `NOTICE.md` and `TRADEMARKS.md`.
