# All experiments: o3-2025-04-16

Provider openai, temperature provider default (model rejected temperature=0), max completion tokens 16384, prompts {'direct': 'direct-verdict-v2', 'extraction': 'fact-extraction-v1 (baseline/grounded/loop)', 'proofs': 'section101-proof-v2'}.

| Method | All | Main 25 | Hard 15 |
|---|---|---|---|
| Solver on hand-written facts (reference) | 40/40 | 25/25 | 15/15 |
| LLM answers directly (Exp 1a) | 36/40 | 24/25 | 12/15 |
| LLM answers directly with chain-of-thought (Exp 1a-CoT) | – | – | – |
| LLM facts → solver, baseline (Exp 1b) | 26/40 | 13/25 | 13/15 |
| LLM facts → solver, grounded (Exp 1b) | 14/25 | 14/25 | – |
| LLM proof on hand-written facts: verdict right (Exp 3) | – | – | – |
| LLM proof: fully valid (strict) | – | – | – |
| LLM proof: valid, ignoring NOT-step format | – | – | – |

Unsafe = SUPPORTED (guilty) when the expected answer is not SUPPORTED.

| Method | Unsafe SUPPORTED (all) |
|---|---|
| LLM answers directly | 2 |
| LLM answers directly with CoT | – |
| LLM facts → solver, baseline | 1 |
| LLM facts → solver, grounded | 0 |

## Exp 2: reading errors (Level 1)

| Mode | Mean F1 | Reading errors | Verdict-changing | Right verdict despite errors | Errors cancel out |
|---|---|---|---|---|---|
| baseline | 0.834 | 62 | 11 | 14 | 0 |
| grounded | 0.799 | 47 | 13 | 10 | 2 |

## Exp 3: reasoning errors in proofs (Level 2)

0 Section 101 questions; 0 invalid responses; 0 proofs reach the right verdict with a real reasoning error.

First error types: none

## Every scenario, every method

| Scenario | Expected | Solver | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Proof verdict | Proof |
|---|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-002 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-003 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-008 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-009 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-010 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-011 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-014 | INSUFFICIENT_INFORMATION | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-015 | CONFLICTING | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-016 | CONTRADICTED | ✓ | ✓ | – | ✓ | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-017 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-018 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-019 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-020 | CONTRADICTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | ✓ | ✗ CONTRADICTED | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-022 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-024 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | – | – |
| SCEN-BNS-025 | SUPPORTED | ✓ | ✓ | – | ✓ | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-001 | SUPPORTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-002 | SUPPORTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-003 | INSUFFICIENT_INFORMATION | ✓ | ✗ CONTRADICTED | – | ✓ | – | – | – |
| HARD-004 | SUPPORTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-005 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | – | – | – |
| HARD-006 | SUPPORTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-007 | INSUFFICIENT_INFORMATION | ✓ | ✗ SUPPORTED | – | ✓ | – | – | – |
| HARD-008 | CONFLICTING | ✓ | ✓ | – | ✗ SUPPORTED | – | – | – |
| HARD-009 | SUPPORTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-010 | SUPPORTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-011 | OUT_OF_SCOPE | ✓ | ✗ SUPPORTED | – | ✓ | – | – | – |
| HARD-012 | CONTRADICTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-013 | SUPPORTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-014 | CONTRADICTED | ✓ | ✓ | – | ✓ | – | – | – |
| HARD-015 | SUPPORTED | ✓ | ✓ | – | ✓ | – | – | – |