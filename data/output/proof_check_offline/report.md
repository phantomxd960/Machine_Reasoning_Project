# Checker self-test (errors inserted by code, no LLM)

- Reference proofs accepted: 19 / 19
- Inserted errors: 219
- Detected: 219
- Correct label at the correct step: 219

| Inserted error | Cases | Detected | Correct label and step |
|---|---|---|---|
| fact_misstated | 19 | 19 | 19 |
| coherent_wrong_fact | 19 | 19 | 19 |
| fabricated_fact | 19 | 19 | 19 |
| conclusion_as_fact | 19 | 19 | 19 |
| unknown_rule | 19 | 19 | 19 |
| wrong_rule | 19 | 19 | 19 |
| rule_not_applicable | 18 | 18 | 18 |
| wrong_logic_value | 15 | 15 | 15 |
| bad_reference | 19 | 19 | 19 |
| verdict_does_not_follow | 19 | 19 | 19 |
| ignored_defence | 11 | 11 | 11 |
| omitted_exception | 11 | 11 | 11 |
| missed_proviso | 4 | 4 | 4 |
| incomplete_case_analysis | 5 | 5 | 5 |
| unsupported_jump | 2 | 2 | 2 |
| conflict_resolved | 1 | 1 | 1 |

This measures whether the checker implements its error taxonomy. It says nothing about how often an LLM makes each error.
