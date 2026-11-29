# LLM proof check: Section 101

- **origin**: LIVE_OPENAI_API
- **provider**: openai
- **model**: o3-2025-04-16
- **prompt_version**: section101-proof-v1
- **scenarios**: 19

## Summary

| Measure | Count |
|---|---|
| responses | 19 |
| invalid responses | 0 |
| checked | 19 |
| verdict correct | 18 |
| proof valid | 13 |
| right verdict flawed proof | 5 |
| wrong verdict | 1 |
| proofs with reasoning or coverage error | 3 |
| propagated steps | 2 |

## First error per proof

| Error type | Group | Proofs | Meaning |
|---|---|---|---|
| MALFORMED_STEP | FORMAT | 3 | The step is not in the required format. |
| UNSUPPORTED_JUMP | REASONING | 1 | Treats an UNKNOWN premise as known (concludes TRUE or FALSE from missing information). |
| WRONG_LOGIC_VALUE | REASONING | 1 | Cited rules and premises are fine, but the truth value is computed wrongly. |
| UNKNOWN_RULE | REASONING | 1 | Cites a rule id that does not exist in Section 101. |

## First reasoning or coverage error per proof (format and justification slips skipped)

| Error type | Proofs |
|---|---|
| UNSUPPORTED_JUMP | 1 |
| WRONG_LOGIC_VALUE | 1 |
| UNKNOWN_RULE | 1 |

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
| SCEN-BNS-009 | SUPPORTED | SUPPORTED | no | MALFORMED_STEP | s7 | Basis must be one of ('FACT', 'RULE', 'NOT_RAISED'). | 0 |
| SCEN-BNS-010 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-011 | SUPPORTED | SUPPORTED | no | MALFORMED_STEP | s13 | A RULE step must list the rule id(s) it uses in 'rules'. | 0 |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | CONTRADICTED | no | UNSUPPORTED_JUMP | s9 | A premise is UNKNOWN, so PrimaFacieMurder(A, B) cannot be concluded FALSE. | 1 |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | yes |  |  |  | 0 |
| SCEN-BNS-015 | CONFLICTING | CONFLICTING | no | WRONG_LOGIC_VALUE | s3 | The cited rule(s) give CONFLICT, not UNKNOWN. | 1 |
| SCEN-BNS-016 | CONTRADICTED | CONTRADICTED | no | MALFORMED_STEP | s4 | A RULE step must list the rule id(s) it uses in 'rules'. | 0 |
| SCEN-BNS-018 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-022 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | no | UNKNOWN_RULE | s8 | No Section 101 rule called ['NOT']. | 0 |
| SCEN-BNS-024 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
