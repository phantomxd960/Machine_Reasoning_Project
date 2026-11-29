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
| proof valid | 3 |
| right verdict flawed proof | 7 |
| wrong verdict | 9 |
| proofs with reasoning or coverage error | 14 |
| propagated steps | 0 |

## First error per proof

| Error type | Group | Proofs | Meaning |
|---|---|---|---|
| OMITTED_STEP | COVERAGE | 7 | Never establishes an atom the verdict depends on. |
| WRONG_BASIS | JUSTIFICATION | 5 | Right value, wrong justification: calls a defence 'not raised' when it was raised and fails on a condition or proviso. |
| UNSUPPORTED_JUMP | REASONING | 2 | Treats an UNKNOWN premise as known (concludes TRUE or FALSE from missing information). |
| CONFLICT_RESOLVED | REASONING | 1 | A fact is stated both ways, but the step picks one side. |
| FACT_MISSTATED | REASONING | 1 | Gives a stated fact the wrong value (e.g. flips its polarity). |

## First reasoning or coverage error per proof (format and justification slips skipped)

| Error type | Proofs |
|---|---|
| OMITTED_STEP | 10 |
| UNSUPPORTED_JUMP | 2 |
| CONFLICT_RESOLVED | 1 |
| FACT_MISSTATED | 1 |

## Per scenario

| Scenario | Expected | LLM verdict | Proof valid | First error | Where | Detail | Inherited steps |
|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-002 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | OMITTED_STEP | end | The proof never establishes CulpableHomicideNotAmountingToMurder(X, Y). | 0 |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | OMITTED_STEP | end | The proof never establishes CulpableHomicideNotAmountingToMurder(A, Z). | 0 |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | OMITTED_STEP | end | The proof never establishes CulpableHomicideNotAmountingToMurder(A, B). | 0 |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | OMITTED_STEP | end | The proof never establishes CulpableHomicideNotAmountingToMurder(A, B). | 0 |
| SCEN-BNS-008 | SUPPORTED | CONTRADICTED | no | WRONG_BASIS | s7 | Trigger ['GraveAndSuddenProvocation(Z, A)'] of RULE-BNS-101-EXC-1 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-009 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s7 | Trigger ['GraveAndSuddenProvocation(Z, A)'] of RULE-BNS-101-EXC-1 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-010 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s7 | Trigger ['GraveAndSuddenProvocation(Z, A)'] of RULE-BNS-101-EXC-1 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-011 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s7 | Trigger ['SuddenFightUponSuddenQuarrel(A, B)'] of RULE-BNS-101-EXC-4 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | no | OMITTED_STEP | end | The proof never establishes ExceptedFromMurder(A, B). | 0 |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | SUPPORTED | no | UNSUPPORTED_JUMP | s4 | RULE-BNS-101-EXC-5 has UNKNOWN premise(s): ['VictimAboveAge18(Z)']. | 0 |
| SCEN-BNS-015 | CONFLICTING | CONFLICTING | no | CONFLICT_RESOLVED | s2 | IntentionToCauseDeath(A, B) is stated both TRUE and FALSE; the step says TRUE. | 0 |
| SCEN-BNS-016 | CONTRADICTED | CONTRADICTED | no | WRONG_BASIS | s5 | Trigger ['SuddenFightUponSuddenQuarrel(A, B)'] of RULE-BNS-101-EXC-4 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-018 | SUPPORTED | INSUFFICIENT_INFORMATION | no | OMITTED_STEP | end | The proof never establishes ExceptedFromMurder(A, B). | 0 |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | OMITTED_STEP | end | The proof never establishes CulpableHomicideNotAmountingToMurder(A, B). | 0 |
| SCEN-BNS-022 | SUPPORTED | SUPPORTED | no | FACT_MISSTATED | s8 | The scenario gives WithoutIllWill(A, B) = FALSE, the step says TRUE. | 0 |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | CONTRADICTED | no | UNSUPPORTED_JUMP | s10 | RULE-BNS-101-EXC-1 has UNKNOWN premise(s): ['GraveAndSuddenProvocation(Z, A)', 'ProvocationByLawfulPublicServant(Z)', 'ProvocationByLawfulPrivateDefence(Z)']. | 0 |
| SCEN-BNS-024 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
