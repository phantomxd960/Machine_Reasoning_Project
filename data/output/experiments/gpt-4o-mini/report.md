# All experiments: gpt-4o-mini

Provider openai, temperature 0, max completion tokens 16384, prompts {'direct': 'direct-verdict-v2', 'extraction': 'fact-extraction-v1 (baseline/grounded/loop)', 'proofs': 'section101-proof-v2', 'direct_cot': 'direct-cot-v1'}.
**Note:** `direct_cot` was run through github as `openai/gpt-4o-mini` (max tokens 4000, temperature 0).

| Method | All | Main 25 | Hard 15 |
|---|---|---|---|
| Solver on hand-written facts (reference) | 40/40 | 25/25 | 15/15 |
| LLM answers directly (Exp 1a) | 28/40 | 18/25 | 10/15 |
| LLM answers directly with chain-of-thought (Exp 1a-CoT) | – | – | – |
| LLM facts → solver, baseline (Exp 1b) | 16/40 | 8/25 | 8/15 |
| LLM facts → solver, grounded (Exp 1b) | 20/40 | 11/25 | 9/15 |
| LLM facts → solver, loop (Exp 1b) | 29/40 | 17/25 | 12/15 |
| LLM proof on hand-written facts: verdict right (Exp 3) | 22/32 | 11/19 | 11/13 |
| LLM proof: fully valid (strict) | 4/32 | 2/19 | 2/13 |
| LLM proof: valid, ignoring NOT-step format | 4/32 | 2/19 | 2/13 |

Unsafe = SUPPORTED (guilty) when the expected answer is not SUPPORTED.

| Method | Unsafe SUPPORTED (all) |
|---|---|
| LLM answers directly | 1 |
| LLM answers directly with CoT | – |
| LLM facts → solver, baseline | 1 |
| LLM facts → solver, grounded | 1 |
| LLM facts → solver, loop | 2 |

## Exp 2: reading errors (Level 1)

| Mode | Mean F1 | Reading errors | Verdict-changing | Right verdict despite errors | Errors cancel out |
|---|---|---|---|---|---|
| baseline | 0.586 | 198 | 23 | 15 | 2 |
| grounded | 0.762 | 84 | 22 | 17 | 5 |
| loop | 0.732 | 121 | 26 | 27 | 8 |

## Exp 3: reasoning errors in proofs (Level 2)

32 Section 101 questions; 0 invalid responses; 18 proofs reach the right verdict with a real reasoning error.

First error types: {'WRONG_BASIS': 9, 'OMITTED_STEP': 5, 'MALFORMED_STEP': 4, 'UNSUPPORTED_JUMP': 4, 'CONFLICT_RESOLVED': 2, 'WRONG_RULE': 2, 'FABRICATED_FACT': 1, 'INCOMPLETE_CASE_ANALYSIS': 1}

## Every scenario, every method

| Scenario | Expected | Solver | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Facts→solver loop | Proof verdict | Proof |
|---|---|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | VALID |
| SCEN-BNS-002 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | VALID |
| SCEN-BNS-003 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | – | – |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✗ CONTRADICTED | SUBSTANTIVE (OMITTED_STEP) |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ CONTRADICTED | ✗ CONTRADICTED | SUBSTANTIVE (OMITTED_STEP) |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✗ CONTRADICTED | SUBSTANTIVE (MALFORMED_STEP) |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ CONTRADICTED | SUBSTANTIVE (OMITTED_STEP) |
| SCEN-BNS-008 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| SCEN-BNS-009 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| SCEN-BNS-010 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| SCEN-BNS-011 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | ✓ | ✓ | – | ✗ CONTRADICTED | ✓ | ✓ | ✓ | SUBSTANTIVE (MALFORMED_STEP) |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | ✓ | ✓ | – | ✗ CONTRADICTED | ✓ | ✓ | ✗ SUPPORTED | SUBSTANTIVE (UNSUPPORTED_JUMP) |
| SCEN-BNS-014 | INSUFFICIENT_INFORMATION | ✓ | ✓ | – | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-015 | CONFLICTING | ✓ | ✗ CONTRADICTED | – | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (CONFLICT_RESOLVED) |
| SCEN-BNS-016 | CONTRADICTED | ✓ | ✓ | – | ✗ CONFLICTING | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| SCEN-BNS-017 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-018 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (OMITTED_STEP) |
| SCEN-BNS-019 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-020 | CONTRADICTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ SUPPORTED | ✗ SUPPORTED | ✗ CONTRADICTED | SUBSTANTIVE (OMITTED_STEP) |
| SCEN-BNS-022 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ CONTRADICTED | SUBSTANTIVE (UNSUPPORTED_JUMP) |
| SCEN-BNS-024 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ CONTRADICTED | SUBSTANTIVE (FABRICATED_FACT) |
| SCEN-BNS-025 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-001 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | SUBSTANTIVE (WRONG_RULE) |
| HARD-002 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✗ CONFLICTING | ✓ | ✓ | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| HARD-003 | INSUFFICIENT_INFORMATION | ✓ | ✓ | – | ✓ | ✓ | ✗ SUPPORTED | ✓ | SUBSTANTIVE (UNSUPPORTED_JUMP) |
| HARD-004 | SUPPORTED | ✓ | ✓ | – | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | VALID |
| HARD-005 | SUPPORTED | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| HARD-006 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | VALID |
| HARD-007 | INSUFFICIENT_INFORMATION | ✓ | ✓ | – | ✗ SUPPORTED | ✓ | ✓ | ✗ CONTRADICTED | SUBSTANTIVE (UNSUPPORTED_JUMP) |
| HARD-008 | CONFLICTING | ✓ | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ SUPPORTED | SUBSTANTIVE (CONFLICT_RESOLVED) |
| HARD-009 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (MALFORMED_STEP) |
| HARD-010 | SUPPORTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | SUBSTANTIVE (WRONG_BASIS) |
| HARD-011 | OUT_OF_SCOPE | ✓ | ✗ SUPPORTED | – | ✓ | ✓ | ✓ | – | – |
| HARD-012 | CONTRADICTED | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | – | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (INCOMPLETE_CASE_ANALYSIS) |
| HARD-013 | SUPPORTED | ✓ | ✓ | – | ✗ CONFLICTING | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| HARD-014 | CONTRADICTED | ✓ | ✓ | – | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | SUBSTANTIVE (WRONG_RULE) |
| HARD-015 | SUPPORTED | ✓ | ✓ | – | ✓ | ✓ | ✓ | ✓ | SUBSTANTIVE (MALFORMED_STEP) |