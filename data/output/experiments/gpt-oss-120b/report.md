# All experiments: openai/gpt-oss-120b

Provider groq, temperature 0, max completion tokens 16384, prompts {'direct': 'direct-verdict-v2', 'extraction': 'fact-extraction-v1 (baseline/grounded/loop)', 'proofs': 'section101-proof-v2', 'direct_cot': 'direct-cot-v1'}.

| Method | All | Main 25 | Hard 15 |
|---|---|---|---|
| Solver on hand-written facts (reference) | 40/40 | 25/25 | 15/15 |
| LLM answers directly (Exp 1a) | 33/40 | 21/25 | 12/15 |
| LLM answers directly with chain-of-thought (Exp 1a-CoT) | 33/40 | 21/25 | 12/15 |
| LLM facts → solver, baseline (Exp 1b) | 26/40 | 13/25 | 13/15 |
| LLM facts → solver, grounded (Exp 1b) | 25/40 | 17/25 | 8/15 |
| LLM proof on hand-written facts: verdict right (Exp 3) | 30/32 | 19/19 | 11/13 |
| LLM proof: fully valid (strict) | 21/32 | 13/19 | 8/13 |
| LLM proof: valid, ignoring NOT-step format | 21/32 | 13/19 | 8/13 |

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

32 Section 101 questions; 0 invalid responses; 9 proofs reach the right verdict with a real reasoning error.

First error types: {'CONFLICT_RESOLVED': 2, 'UNSUPPORTED_JUMP': 2, 'BAD_REFERENCE': 1, 'OMITTED_STEP': 1, 'CONCLUSION_AS_FACT': 1, 'WRONG_RULE': 1, 'WRONG_LOGIC_VALUE': 1, 'WRONG_BASIS': 1, 'INCOMPLETE_CASE_ANALYSIS': 1}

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
| SCEN-BNS-009 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | VALID |
| SCEN-BNS-010 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | VALID |
| SCEN-BNS-011 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | VALID |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (CONCLUSION_AS_FACT) |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | VALID |
| SCEN-BNS-014 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-015 | CONFLICTING | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (CONFLICT_RESOLVED) |
| SCEN-BNS-016 | CONTRADICTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| SCEN-BNS-017 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-018 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| SCEN-BNS-019 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-020 | CONTRADICTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | ✓ | ✗ CONTRADICTED | ✗ CONTRADICTED | ✓ | ✓ | ✓ | VALID |
| SCEN-BNS-022 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | ✓ | ✗ SUPPORTED | ✗ SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | SUBSTANTIVE (WRONG_RULE) |
| SCEN-BNS-024 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (WRONG_LOGIC_VALUE) |
| SCEN-BNS-025 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | – | – |
| HARD-001 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | VALID |
| HARD-002 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| HARD-003 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (UNSUPPORTED_JUMP) |
| HARD-004 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| HARD-005 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | SUBSTANTIVE (WRONG_BASIS) |
| HARD-006 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| HARD-007 | INSUFFICIENT_INFORMATION | ✓ | ✗ SUPPORTED | ✗ SUPPORTED | ✓ | ✓ | ✗ SUPPORTED | SUBSTANTIVE (UNSUPPORTED_JUMP) |
| HARD-008 | CONFLICTING | ✓ | ✗ OUT_OF_SCOPE | ✓ | ✗ SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✓ | SUBSTANTIVE (CONFLICT_RESOLVED) |
| HARD-009 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | VALID |
| HARD-010 | SUPPORTED | ✓ | ✓ | ✗ OUT_OF_SCOPE | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | VALID |
| HARD-011 | OUT_OF_SCOPE | ✓ | ✗ SUPPORTED | ✗ SUPPORTED | ✓ | ✓ | – | – |
| HARD-012 | CONTRADICTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (INCOMPLETE_CASE_ANALYSIS) |
| HARD-013 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ CONFLICTING | – | – |
| HARD-014 | CONTRADICTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | VALID |
| HARD-015 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | VALID |