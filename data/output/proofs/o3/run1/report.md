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
| verdict correct | 19 |
| proof valid | 18 |
| right verdict flawed proof | 1 |
| wrong verdict | 0 |
| proofs with reasoning or coverage error | 0 |
| propagated steps | 0 |

## First error per proof

| Error type | Group | Proofs | Meaning |
|---|---|---|---|
| MALFORMED_STEP | FORMAT | 1 | The step is not in the required format. |

## First reasoning or coverage error per proof (format and justification slips skipped)

| Error type | Proofs |
|---|---|

## Per scenario

| Scenario | Expected | LLM verdict | Proof valid | First error | Where | Detail | Inherited steps |
|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-002 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-008 | SUPPORTED | SUPPORTED | no | MALFORMED_STEP | s7 | A RULE step must list the rule id(s) it uses in 'rules'. | 0 |
| SCEN-BNS-009 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-010 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-011 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | yes |  |  |  | 0 |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | yes |  |  |  | 0 |
| SCEN-BNS-015 | CONFLICTING | CONFLICTING | yes |  |  |  | 0 |
| SCEN-BNS-016 | CONTRADICTED | CONTRADICTED | yes |  |  |  | 0 |
| SCEN-BNS-018 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-022 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-024 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
