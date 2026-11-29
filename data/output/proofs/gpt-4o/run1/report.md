# LLM proof check: Section 101

- **origin**: LIVE_OPENAI_API
- **provider**: openai
- **model**: gpt-4o-2024-11-20
- **prompt_version**: section101-proof-v1
- **scenarios**: 19

## Summary

| Measure | Count |
|---|---|
| responses | 19 |
| invalid responses | 0 |
| checked | 19 |
| verdict correct | 18 |
| proof valid | 16 |
| right verdict flawed proof | 2 |
| wrong verdict | 1 |
| proofs with reasoning or coverage error | 1 |
| propagated steps | 0 |

## First error per proof

| Error type | Group | Proofs | Meaning |
|---|---|---|---|
| WRONG_BASIS | JUSTIFICATION | 2 | Right value, wrong justification: calls a defence 'not raised' when it was raised and fails on a condition or proviso. |
| UNSUPPORTED_JUMP | REASONING | 1 | Treats an UNKNOWN premise as known (concludes TRUE or FALSE from missing information). |

## First reasoning or coverage error per proof (format and justification slips skipped)

| Error type | Proofs |
|---|---|
| UNSUPPORTED_JUMP | 1 |

## Per scenario

| Scenario | Expected | LLM verdict | Proof valid | First error | Where | Detail | Inherited steps |
|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-002 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-008 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-009 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s7 | Trigger ['GraveAndSuddenProvocation(Z, A)'] of RULE-BNS-101-EXC-1 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-010 | SUPPORTED | SUPPORTED | no | WRONG_BASIS | s7 | Trigger ['GraveAndSuddenProvocation(Z, A)'] of RULE-BNS-101-EXC-1 is TRUE, so the defence is raised; FALSE is right, but because a condition or proviso fails, not because it was not raised. | 0 |
| SCEN-BNS-011 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | CONTRADICTED | no | UNSUPPORTED_JUMP | s11 | A premise is UNKNOWN, so PrimaFacieMurder(A, B) cannot be concluded FALSE. | 0 |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | yes |  |  |  | 0 |
| SCEN-BNS-015 | CONFLICTING | CONFLICTING | yes |  |  |  | 0 |
| SCEN-BNS-016 | CONTRADICTED | CONTRADICTED | yes |  |  |  | 0 |
| SCEN-BNS-018 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-022 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-024 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
