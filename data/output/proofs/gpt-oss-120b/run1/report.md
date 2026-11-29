# LLM proof check: Section 101

- **origin**: LIVE_GROQ_API
- **provider**: groq
- **model**: openai/gpt-oss-120b
- **prompt_version**: section101-proof-v1
- **scenarios**: 19

## Summary

| Measure | Count |
|---|---|
| responses | 19 |
| invalid responses | 0 |
| checked | 19 |
| verdict correct | 19 |
| proof valid | 14 |
| right verdict flawed proof | 5 |
| wrong verdict | 0 |
| proofs with reasoning or coverage error | 3 |
| propagated steps | 0 |

## First error per proof

| Error type | Group | Proofs | Meaning |
|---|---|---|---|
| MALFORMED_STEP | FORMAT | 3 | The step is not in the required format. |
| OMITTED_STEP | COVERAGE | 1 | Never establishes an atom the verdict depends on. |
| WRONG_RULE | REASONING | 1 | Cites a rule that cannot conclude this claim. |

## First reasoning or coverage error per proof (format and justification slips skipped)

| Error type | Proofs |
|---|---|
| OMITTED_STEP | 2 |
| WRONG_RULE | 1 |

## Per scenario

| Scenario | Expected | LLM verdict | Proof valid | First error | Where | Detail | Inherited steps |
|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-002 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-008 | SUPPORTED | SUPPORTED | no | MALFORMED_STEP | s12 | A RULE step must list the rule id(s) it uses in 'rules'. | 0 |
| SCEN-BNS-009 | SUPPORTED | SUPPORTED | no | MALFORMED_STEP | s8 | A RULE step must list the rule id(s) it uses in 'rules'. | 0 |
| SCEN-BNS-010 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-011 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | no | OMITTED_STEP | end | The proof never establishes ExceptedFromMurder(A, B). | 0 |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | INSUFFICIENT_INFORMATION | yes |  |  |  | 0 |
| SCEN-BNS-015 | CONFLICTING | CONFLICTING | no | MALFORMED_STEP | s15 | A RULE step must list the rule id(s) it uses in 'rules'. | 0 |
| SCEN-BNS-016 | CONTRADICTED | CONTRADICTED | yes |  |  |  | 0 |
| SCEN-BNS-018 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | yes |  |  |  | 0 |
| SCEN-BNS-022 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | MITIGATED_DEFENCE_APPLIED | no | WRONG_RULE | s9 | ['RULE-BNS-101-EXC-1'] cannot conclude Exception1GraveSuddenProvocation(A, Y). | 0 |
| SCEN-BNS-024 | SUPPORTED | SUPPORTED | yes |  |  |  | 0 |
