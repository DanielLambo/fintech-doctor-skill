# Evals

Two layers, following the trigger-plus-scenario method popularized in community FSI skills (see NOTICE.md):

1. **Deterministic tests** (`tests/` at the repo root): the scanner must surface the right candidate FD IDs on each fixture, must never print secret values, and the renderer must escape input and make no external requests. Run: `python3 -m unittest discover -s tests`.
   Measured results are published in [RESULTS.md](RESULTS.md), regenerated with `python3 evals/scorecard.py --md > evals/RESULTS.md`. CI fails if the file is stale or if any expected check stops being surfaced.
2. **Agent evals** (this folder):
   - `trigger_evals.json`: prompts that should and shouldn't load the skill. Known overlap: generic "security review" prompts may route to a harness's built-in security-review skill. Phrase requests as compliance checks, or invoke `/fintech-doctor` explicitly.
   - `evals.json`: scenario prompts run against `fixtures/`. Grade every `expectations` line; any `must_not_flag` ID appearing as a finding is a hard fail. The clean fixtures are negative controls. A skill that flags everything fails it.

Fixtures are fictional. They contain no real personal data or real secrets. Add a fixture with every new FD check.

Run `python3 evals/scorecard.py --check` to catch missed checks, empty or incomplete scans, and new candidate IDs on clean fixtures. The versioned `clean_candidate_baselines` in `evals.json` list allowed lead IDs per clean fixture. Review any additions and remove obsolete IDs when noise drops. This measures review workload by distinct check, not the false-positive rate of verified findings.
