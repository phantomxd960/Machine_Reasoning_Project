# Two-level error detection

**Level 1 (reading):** the LLM reads the story and writes facts; each fact is compared with the hand-written facts, and the engine is rerun with each single error repaired to see whether it changes the verdict.
**Level 2 (reasoning):** the LLM is given the hand-written facts and the rules and writes a proof; every step is checked against the solver.

## Level 1: reading errors (real saved LLM extractions)

| Model | Mode | Verdict correct | Unsafe convictions | Reading errors | Verdict-changing errors | Right verdict despite errors | ...of which errors cancel out |
|---|---|---|---|---|---|---|---|
| gpt-4o-mini | baseline | 9/20 | 0 | 88 | 10 | 8 | 1 |
| gpt-4o-mini | grounded | 10/20 | 0 | 40 | 7 | 9 | 2 |
| gpt-4o-mini | loop | 15/20 | 0 | 62 | 11 | 14 | 4 |
| gpt-4o | baseline | 10/20 | 0 | 38 | 10 | 8 | 1 |
| gpt-4o | grounded | 12/20 | 1 | 26 | 7 | 9 | 0 |
| gpt-4o | loop | 13/20 | 2 | 35 | 9 | 11 | 0 |

### Which reading errors change the verdict

| Error type | Meaning | gpt-4o-mini baseline | gpt-4o-mini grounded | gpt-4o-mini loop | gpt-4o baseline | gpt-4o grounded | gpt-4o loop |
|---|---|---|---|---|---|---|---|
| FABRICATED_FACT | States a fact the scenario does not state. | 4 of 59 | 0 of 4 | 4 of 33 | 2 of 12 | 0 of 3 | 3 of 15 |
| CONCLUSION_AS_FACT | States a rule conclusion as if it were read in the text. | 0 | 0 | 0 of 1 | 0 | 0 | 0 |
| MISSED_FACT | Leaves out a stated fact. | 5 of 19 | 6 of 28 | 5 of 17 | 6 of 15 | 6 of 16 | 2 of 11 |
| WRONG_POLARITY | Right fact, opposite truth value. | 0 | 1 of 1 | 2 of 3 | 0 of 1 | 0 | 1 of 1 |
| CONFLICT_COLLAPSED | Fact stated both ways, only one side extracted. | 0 | 0 | 0 | 1 of 1 | 1 of 1 | 1 of 1 |
| INVENTED_CONFLICT | Extracted both ways, but stated only one way. | 0 | 0 | 0 | 0 | 0 | 0 |
| WRONG_PREDICATE | Stated fact written with a different predicate. | 1 of 5 | 0 of 4 | 0 of 5 | 1 of 2 | 0 of 1 | 2 of 2 |
| WRONG_ARGUMENTS | Right predicate, wrong or swapped people. | 0 of 1 | 0 | 0 | 0 of 3 | 0 of 1 | 0 of 1 |
| WRONG_CONSTANT | Right predicate and people, different constant name. | 0 of 4 | 0 of 3 | 0 of 3 | 0 of 4 | 0 of 4 | 0 of 4 |

Cells read *verdict-changing of total*.

### Per scenario: gpt-4o-mini, loop mode

| Scenario | Correct verdict | Verdict from LLM facts | Verdict-changing reading errors |
|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-002 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-003 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | INSUFFICIENT_INFORMATION ✗ | WRONG_POLARITY: IntentionToCauseDeath(X, Y) |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED ✗ | WRONG_POLARITY: IntentionToCauseDeath(A, Z); FABRICATED_FACT: IntentionToCauseBodilyInjury(A, Z); FABRICATED_FACT: WithoutLawfulExcuse(A) |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | INSUFFICIENT_INFORMATION ✗ | MISSED_FACT: IntentionToCauseBodilyInjury(A, B) |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | — |
| SCEN-BNS-008 | SUPPORTED | SUPPORTED | FABRICATED_FACT: TookUndueAdvantageOrActedCruelly(A) |
| SCEN-BNS-009 | SUPPORTED | SUPPORTED | MISSED_FACT: GraveAndSuddenProvocation(Z, A) |
| SCEN-BNS-010 | SUPPORTED | SUPPORTED | MISSED_FACT: GraveAndSuddenProvocation(Z, A) |
| SCEN-BNS-011 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | — |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | — |
| SCEN-BNS-014 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | — |
| SCEN-BNS-015 | CONFLICTING | CONFLICTING | — |
| SCEN-BNS-016 | CONTRADICTED | CONTRADICTED | FABRICATED_FACT: TookUndueAdvantageOrActedCruelly(A) |
| SCEN-BNS-017 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-018 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-019 | SUPPORTED | INSUFFICIENT_INFORMATION ✗ | MISSED_FACT: FraudulentlyOrDishonestlyInducesDelivery(A, Z, Money50Lakh) |
| SCEN-BNS-020 | CONTRADICTED | INSUFFICIENT_INFORMATION ✗ | MISSED_FACT: Deceives(A, Z) |

### Per scenario: gpt-4o, loop mode

| Scenario | Correct verdict | Verdict from LLM facts | Verdict-changing reading errors |
|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-002 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-003 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | INSUFFICIENT_INFORMATION ✗ | WRONG_PREDICATE: IntentionToCauseDeath(X, Y) → IntentionToCauseBodilyInjury(X, Y) |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED ✗ | WRONG_POLARITY: IntentionToCauseDeath(A, Z); FABRICATED_FACT: IntentionToCauseBodilyInjury(A, Z); FABRICATED_FACT: WithoutLawfulExcuse(A) |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | — |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | — |
| SCEN-BNS-008 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-009 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-010 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-011 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | — |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | — |
| SCEN-BNS-014 | INSUFFICIENT_INFORMATION | SUPPORTED ✗ | FABRICATED_FACT: IntentionallyInducesHarmfulActOrOmission(A, B) |
| SCEN-BNS-015 | CONFLICTING | SUPPORTED ✗ | CONFLICT_COLLAPSED: IntentionToCauseDeath(A, B) |
| SCEN-BNS-016 | CONTRADICTED | INSUFFICIENT_INFORMATION ✗ | MISSED_FACT: WithoutPremeditation(A) |
| SCEN-BNS-017 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-018 | SUPPORTED | INSUFFICIENT_INFORMATION ✗ | WRONG_PREDICATE: IntentionToCauseDeath(A, B) → IntentionToCauseBodilyInjury(A, B) |
| SCEN-BNS-019 | SUPPORTED | SUPPORTED | — |
| SCEN-BNS-020 | CONTRADICTED | INSUFFICIENT_INFORMATION ✗ | MISSED_FACT: Deceives(A, Z) |

## Level 2: reasoning errors (LLM proof given the hand-written facts)

Not run yet. Run `python run_proof_check_experiment.py --live --provider groq` with your API key, then rerun this script with `--proof-results data/output/proof_check_groq_live/results.json`.


## How to read this

- A reading error that does not change the verdict is still an error: the pipeline was right for the wrong reason, and a slightly different case could expose it.
- *Verdict-changing* means repairing that one error alone changes the engine's verdict. Errors that only matter in combination are counted as non-changing.
- When a scenario has the right verdict but still lists a verdict-changing error, two errors cancel out (e.g. an invented defence defeated by an invented proviso). The verdict is right by luck; fixing only one of the errors breaks it.
- WRONG_PREDICATE / WRONG_ARGUMENTS / WRONG_CONSTANT pair a missed fact with an invented one about the same people. This pairing is a heuristic; check the atoms listed.
- The two levels use different inputs on purpose. Level 1 errors come from reading the story; Level 2 errors come from reasoning over correct facts. Neither is mixed into the other.
- All scenarios and hand-written facts are self-authored and not legally validated.
