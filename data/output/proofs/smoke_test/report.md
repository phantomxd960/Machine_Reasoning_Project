# LLM proof check: Section 101

- **origin**: LIVE_OPENAI_API
- **provider**: openai
- **model**: gpt-4o-mini-2024-07-18
- **prompt_version**: section101-proof-v1
- **scenarios**: 19

## Summary

| Measure | Count |
|---|---|
| responses | 19 |
| invalid responses | 0 |
| checked | 19 |
| verdict correct | 10 |
| proof valid | 2 |
| right verdict flawed proof | 8 |
| wrong verdict | 9 |
| proofs with reasoning or coverage error | 15 |
| propagated steps | 2 |

## First error per proof

| Error type | Group | Proofs | Meaning |
|---|---|---|---|
| WRONG_BASIS | JUSTIFICATION | 5 | Right value, wrong justification: calls a defence 'not raised' when it was raised and fails on a condition or proviso. |
| OMITTED_STEP | COVERAGE | 4 | Never establishes an atom the verdict depends on. |
| UNSUPPORTED_JUMP | REASONING | 3 | Treats an UNKNOWN premise as known (concludes TRUE or FALSE from missing information). |
| FACT_MISSTATED | REASONING | 2 | Gives a stated fact the wrong value (e.g. flips its polarity). |
| MALFORMED_STEP | FORMAT | 1 | The step is not in the required format. |
| CONFLICT_RESOLVED | REASONING | 1 | A fact is stated both ways, but the step picks one side. |
| FABRICATED_FACT | REASONING | 1 | Asserts TRUE/FALSE for a fact the scenario never states. |

## First reasoning or coverage error per proof (format and justification slips skipped)

| Error type | Proofs |
|---|---|
| OMITTED_STEP | 8 |
| UNSUPPORTED_JUMP | 3 |
| FACT_MISSTATED | 2 |
| CONFLICT_RESOLVED | 1 |
| FABRICATED_FACT | 1 |

## Per scenario

| Scenario | Expected | LLM verdict | Proof valid | First error | Where | Detail | Inherited steps |
|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-002 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | OMITTED_STEP | end | The proof never establishes CulpableHomicideNotAmountingToMurder(X, Y). | 0 |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | OMITTED_STEP | end | The proof never establishes CulpableHomicideNotAmountingToMurder(A, Z). | 0 |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | SUPPORTED | no | FACT_MISSTATED | s7 | The scenario gives TookUndueAdvantageOrActedCruelly(A) = FALSE, the step says TRUE. | 0 |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | OMITTED_STEP | end | The proof never establishes CulpableHomicideNotAmountingToMurder(A, B). | 0 |
| SCEN-BNS-008 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s6 | Trigger ['GraveAndSuddenProvocation(Z, A)'] of RULE-BNS-101-EXC-1 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-009 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s7 | Trigger ['GraveAndSuddenProvocation(Z, A)'] of RULE-BNS-101-EXC-1 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-010 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s7 | Trigger ['GraveAndSuddenProvocation(Z, A)'] of RULE-BNS-101-EXC-1 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-011 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s6 | Trigger ['SuddenFightUponSuddenQuarrel(A, B)'] of RULE-BNS-101-EXC-4 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | no | MALFORMED_STEP | s7 | Basis must be one of ('FACT', 'RULE', 'NOT_RAISED'). | 0 |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | SUPPORTED | no | UNSUPPORTED_JUMP | s4 | RULE-BNS-101-EXC-5 has UNKNOWN premise(s): ['VictimAboveAge18(Z)']. | 0 |
| SCEN-BNS-015 | CONFLICTING | CONFLICTING | no | CONFLICT_RESOLVED | s2 | IntentionToCauseDeath(A, B) is stated both TRUE and FALSE; the step says TRUE. | 0 |
| SCEN-BNS-016 | CONTRADICTED | CONTRADICTED | no | WRONG_BASIS | s5 | Trigger ['SuddenFightUponSuddenQuarrel(A, B)'] of RULE-BNS-101-EXC-4 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-018 | SUPPORTED | INSUFFICIENT_INFORMATION | no | OMITTED_STEP | end | The proof never establishes ExceptedFromMurder(A, B). | 0 |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | UNSUPPORTED_JUMP | s4 | RULE-BNS-101-CL-B has UNKNOWN premise(s): ['KnowsInjuryLikelyToCauseDeath(A, B)']. | 0 |
| SCEN-BNS-022 | SUPPORTED | SUPPORTED | no | FACT_MISSTATED | s8 | The scenario gives WithoutIllWill(A, B) = FALSE, the step says TRUE. | 0 |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | UNSUPPORTED_JUMP | s10 | RULE-BNS-101-EXC-1 has UNKNOWN premise(s): ['GraveAndSuddenProvocation(Z, A)', 'ProvocationByLawfulPublicServant(Z)', 'ProvocationByLawfulPrivateDefence(Z)']. | 0 |
| SCEN-BNS-024 | SUPPORTED | CONTRADICTED | no | FABRICATED_FACT | s6 | ProvocationVoluntarilySought(A) is not stated in the scenario. | 2 |
