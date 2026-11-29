# All experiments: openai/gpt-oss-120b

Provider groq, temperature 0, max completion tokens 16384, prompts {'direct': 'direct-verdict-v2', 'extraction': 'fact-extraction-v1 (baseline/grounded/loop)', 'proofs': 'section101-proof-v2', 'direct_cot': 'direct-cot-v1'}.

| Method | All | Main 25 | Hard 15 |
|---|---|---|---|
| Solver on hand-written facts (reference) | 40/40 | 25/25 | 15/15 |
| LLM answers directly (Exp 1a) | 33/40 | 21/25 | 12/15 |
| LLM answers directly with chain-of-thought (Exp 1a-CoT) | 33/40 | 21/25 | 12/15 |
| LLM facts → solver, baseline (Exp 1b) | 26/40 | 13/25 | 13/15 |
| LLM facts → solver, grounded (Exp 1b) | 25/40 | 17/25 | 8/15 |
| LLM proof on hand-written facts: verdict right (Exp 3) | 7/7 | 7/7 | – |
| LLM proof: fully valid (strict) | 5/7 | 5/7 | – |
| LLM proof: valid, ignoring NOT-step format | 5/7 | 5/7 | – |

Unsafe = SUPPORTED (guilty) when the expected answer is not SUPPORTED.

| Method | Unsafe SUPPORTED (all) |
|---|---|
| LLM answers directly | 4 |
| LLM answers directly with CoT | 4 |
| LLM facts → solver, baseline | 1 |
| LLM facts → solver, grounded | 0 |

## Exp 2: reading errors (Level 1)

| Mode | Mean F1 | Reading errors | Verdict-changing | Right verdict despite errors | Errors cancel out |
|---|---|---|---|---|---|
| baseline | 0.814 | 68 | 13 | 17 | 0 |
| grounded | 0.809 | 76 | 16 | 18 | 1 |

## Exp 3: reasoning errors in proofs (Level 2)

7 Section 101 questions; 0 invalid responses; 2 proofs reach the right verdict with a real reasoning error.

First error types: {'BAD_REFERENCE': 1, 'OMITTED_STEP': 1}

## Every scenario, every method

| Scenario | Expected | Solver | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Proof verdict | Proof |
|---|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | VALID |
| SCEN-BNS-002 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (BAD_REFERENCE) |
| SCEN-BNS-003 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (OMITTED_STEP) |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | ✓ | ✗ SUPPORTED | ✗ SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | VALID |
| SCEN-BNS-008 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| SCEN-BNS-009 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-010 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-011 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-014 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-015 | CONFLICTING | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-016 | CONTRADICTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-017 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-018 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-019 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-020 | CONTRADICTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | ✓ | ✗ CONTRADICTED | ✗ CONTRADICTED | ✓ | ✓ | – | – |
| SCEN-BNS-022 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | ✓ | ✗ SUPPORTED | ✗ SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-024 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-025 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | – | – |
| HARD-001 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| HARD-002 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-003 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| HARD-004 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-005 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-006 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-007 | INSUFFICIENT_INFORMATION | ✓ | ✗ SUPPORTED | ✗ SUPPORTED | ✓ | ✓ | – | – |
| HARD-008 | CONFLICTING | ✓ | ✗ OUT_OF_SCOPE | ✓ | ✗ SUPPORTED | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-009 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| HARD-010 | SUPPORTED | ✓ | ✓ | ✗ OUT_OF_SCOPE | ✓ | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-011 | OUT_OF_SCOPE | ✓ | ✗ SUPPORTED | ✗ SUPPORTED | ✓ | ✓ | – | – |
| HARD-012 | CONTRADICTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| HARD-013 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ CONFLICTING | – | – |
| HARD-014 | CONTRADICTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| HARD-015 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |