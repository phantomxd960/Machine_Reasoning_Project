# Detecting errors in LLM-written Section 101 proofs

## Idea

The LLM is given the scenario **facts** (hand-written, never the narrative) and the
**Section 101 rules**, and must write a **step-by-step proof** ending in a verdict.
The checker verifies every step and reports the **first wrong step** and its
**error type**. Because the facts are given, every error found is a reasoning error,
not a reading error.

```
facts + rules ──► LLM writes proof (JSON steps + verdict)
                              │
                              ▼
               checker: for each step, in order
                 1. format and references
                 2. local check: does the claim follow from the facts and the
                    LLM's OWN earlier claims, using the cited rule?
                 3. global check: is the claim actually true?
               then: are all required atoms covered? does the verdict follow?
                              │
                              ▼
               first error + label, inherited (PROPAGATED) steps, verdict check
```

A step that is locally valid but globally false is **PROPAGATED**: it reasoned
correctly from an earlier mistake. Only locally invalid steps are root errors, so
one misread fact produces one root error, not a cascade.

## Proof format

```json
{"steps": [
  {"id": "s1", "claim": "CausesDeath(A, Z)", "value": "TRUE", "basis": "FACT", "rules": [], "uses": []},
  {"id": "s3", "claim": "PrimaFacieMurder(A, Z)", "value": "TRUE", "basis": "RULE",
   "rules": ["RULE-BNS-101-CL-A"], "uses": ["s1", "s2"]},
  {"id": "s9", "claim": "Exception2PrivateDefence(A, Z)", "value": "FALSE", "basis": "NOT_RAISED",
   "rules": [], "uses": ["s8"]}
 ],
 "verdict": "SUPPORTED", "explanation": "..."}
```

- `value`: TRUE, FALSE, UNKNOWN, CONFLICT
- `basis`: FACT (read from the facts), RULE (derived with the cited rules),
  NOT_RAISED (an exception whose trigger fact is not TRUE)
- A FALSE conclusion must cite every rule that could derive it.

## Error types

| Group | Label | Meaning |
|---|---|---|
| Facts | FABRICATED_FACT | Asserts TRUE/FALSE for a fact the scenario never states |
| | FACT_MISSTATED | Gives a stated fact the wrong value |
| | CONFLICT_RESOLVED | Fact stated both ways, but one side is picked |
| | CONCLUSION_AS_FACT | Treats a legal conclusion as a given fact |
| Rules | UNKNOWN_RULE | Rule id does not exist |
| | WRONG_RULE | Rule cannot conclude this claim |
| | RULE_NOT_APPLICABLE | Concludes TRUE although a premise is FALSE |
| | MISSED_PROVISO | Grants an exception although a proviso defeats it |
| | UNSUPPORTED_JUMP | Treats UNKNOWN as known (the closed-world mistake) |
| | CONFLICT_IGNORED | A premise is CONFLICT but a definite value is concluded |
| | INCOMPLETE_CASE_ANALYSIS | Concludes FALSE without ruling out every rule |
| | WRONG_LOGIC_VALUE | Correct rule and premises, wrong truth value |
| | IGNORED_DEFENCE | Says an exception is not raised although its trigger is TRUE, and it does not fail on its conditions |
| | WRONG_BASIS | Right value, wrong justification: calls a raised defence that fails on a condition or proviso "not raised" |
| Structure | MALFORMED_STEP, BAD_REFERENCE | Format errors |
| | OMITTED_EXCEPTION, OMITTED_STEP | A required atom is never established |
| | VERDICT_DOES_NOT_FOLLOW | Verdict contradicts the proof's own steps |
| | WRONG_VERDICT | Wrong verdict with no wrong step found |
| (inherited) | PROPAGATED | Valid inference from an earlier wrong step |

## Example: the provocation trap (SCEN-BNS-008)

A deliberately provoked Z in order to shoot him. A proof that grants the provocation defence:

| Step | Claim | LLM | Checker |
|---|---|---|---|
| s3 | PrimaFacieMurder(A, Z) | TRUE | ✓ |
| s6 | Exception1GraveSuddenProvocation(A, Z) | TRUE | **MISSED_PROVISO**: ProvocationVoluntarilySought(A) holds |
| s7 | ExceptedFromMurder(A, Z) | TRUE | PROPAGATED |
| s8 | Murder(A, Z) | FALSE | PROPAGATED |
| s9 | CulpableHomicideNotAmountingToMurder(A, Z) | TRUE | PROPAGATED |
| verdict | MITIGATED_DEFENCE_APPLIED | | wrong (expected SUPPORTED) |

One root cause at s6. Steps s7–s9 are valid inferences that inherit it.
(`tests/test_llm_proof_checker.py::test_provocation_granted_despite_proviso`)

## Error groups

Each label belongs to a group, so a format slip is not counted as a reasoning mistake:
FORMAT (MALFORMED_STEP, BAD_REFERENCE), JUSTIFICATION (WRONG_BASIS), COVERAGE (OMITTED_*),
VERDICT (VERDICT_DOES_NOT_FOLLOW, WRONG_VERDICT), INHERITED (PROPAGATED) and REASONING (all
others). The report gives both the first error and the first REASONING or COVERAGE error.

## Changes after the first live run (checker v2, 2026-11-28)

The first live run (GPT-4o-mini, 19 scenarios) exposed three places where the checker
contradicted its own stated policy. They were fixed for all models alike:

1. **Unraised exceptions need not be combined.** A FALSE `ExceptedFromMurder` no longer has
   to cite the combining rule of an exception whose trigger is not TRUE (consistent with
   NOT_RAISED and with the coverage check). Before: false INCOMPLETE_CASE_ANALYSIS.
2. **Negated claims are read for what they say.** `~P = v` is checked as `P = NOT v` (with a
   note), instead of being a format error. Before: a double negative that reversed a fact was
   hidden as MALFORMED_STEP.
3. **WRONG_BASIS** separates "raised but defeated, called not raised" (right value) from
   IGNORED_DEFENCE (the defence should apply or is unresolved). Before: all were IGNORED_DEFENCE.

Effect on the GPT-4o-mini run: fully valid proofs 0 → 2 of 19; verdict accuracy unchanged (10/19).
Because these fixes were made after seeing one model's output, report the checker version
with every result.

## Semantics and assumptions

- Four values. AND: FALSE > CONFLICT > UNKNOWN > TRUE. OR: TRUE > CONFLICT > UNKNOWN > FALSE.
  Without CONFLICT this is the engine's Kleene logic.
- Open world: unstated facts are UNKNOWN.
- Rule completion: an atom is FALSE when every Section 101 rule for it fails.
- Raised defences (Murder questions only): an exception counts as FALSE unless its
  trigger fact is TRUE, matching the main engine. When the question is the exception
  itself, its rule is evaluated directly.
- Premises a proof never establishes are looked up in the facts (or the true derived
  value), so a skipped step is not itself an error; it is not credited either.
- The checker's ground truth gives the same verdict as `bns_verifier/engine.py` on all
  19 Section 101 benchmark scenarios (tested).

## Checker self-test (no LLM)

`python run_proof_check_experiment.py` builds a correct reference proof for each of the
19 Section 101 scenarios, then inserts errors with 16 operators (for example, flip a
stated fact, cite a non-existent rule, grant a defeated exception, or build a whole
proof consistently from one misread fact).

| Result | Count |
|---|---|
| Reference proofs accepted | 19 / 19 |
| Inserted errors | 219 |
| Detected | 219 |
| Correct label at the correct step | 219 |

With `--scenarios all` (the 19 main plus 13 hard Section 101 questions) the same test inserts 362 errors and
finds all 362 with the right label at the right step.

This shows that the checker implements its taxonomy consistently. **It is not evidence
about LLM error rates.** The operators and the checker were written together, so a
real LLM may make errors that fall between labels. Report the live run for that.

## Live run (needs your API key)

```console
# PowerShell: $env:GROQ_API_KEY = "..."   bash: export GROQ_API_KEY=...
python run_proof_check_experiment.py --live --provider groq
python run_proof_check_experiment.py --live --provider openai --model gpt-4o-mini
python run_proof_check_experiment.py --live --provider groq --resume   # after an interruption
```

The run makes 19 calls (one per Section 101 scenario) at temperature 0, saves the exact prompts and raw
responses in `data/output/proof_check_<provider>_live/responses.json`, and writes
`results.json` and `report.md`. Key measures:

- `verdict_correct`: proofs with the right verdict
- `proof_valid`: proofs with no wrong step
- `right_verdict_flawed_proof`: right verdict, wrong reasoning (the headline number)
- `first_error_types`: how often each error type is the first mistake

Invalid or refused responses are kept and counted, never retried selectively. There is
no simulated fallback. One run of 15 scenarios is not statistically reliable: repeat
runs and models before drawing conclusions.

## Limits

- 19 self-authored scenarios. The facts and rules are the project's draft formalisation,
  not legally validated.
- Only Section 101 (clauses a–d, Exceptions 1–5, provisos, final and mitigated rules).
- Facts are given as logic, so extraction errors are deliberately out of scope.
- A proof can reach a right step by a route the checker does not recognise (for
  example, an argument written only in the explanation). Only the JSON steps are checked.
