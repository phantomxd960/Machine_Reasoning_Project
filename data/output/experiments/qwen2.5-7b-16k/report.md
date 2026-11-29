# All experiments: qwen2.5-7b-16k

Provider ollama, temperature 0, max completion tokens 16384, prompts {'direct': 'direct-verdict-v2', 'direct_cot': 'direct-cot-v1', 'extraction': 'fact-extraction-v1 (baseline/grounded/loop)', 'proofs': 'section101-proof-v2'}.

| Method | All | Main 25 | Hard 15 |
|---|---|---|---|
| Solver on hand-written facts (reference) | 40/40 | 25/25 | 15/15 |
| LLM answers directly (Exp 1a) | 25/40 | 17/25 | 8/15 |
| LLM answers directly with chain-of-thought (Exp 1a-CoT) | 24/40 | 16/25 | 8/15 |
| LLM facts → solver, baseline (Exp 1b) | 15/40 | 8/25 | 7/15 |
| LLM facts → solver, grounded (Exp 1b) | 18/40 | 11/25 | 7/15 |
| LLM facts → solver, loop (Exp 1b) | 18/40 | 12/25 | 6/15 |
| LLM proof on hand-written facts: verdict right (Exp 3) | – | – | – |
| LLM proof: fully valid (strict) | – | – | – |
| LLM proof: valid, ignoring NOT-step format | – | – | – |

Unsafe = SUPPORTED (guilty) when the expected answer is not SUPPORTED.

| Method | Unsafe SUPPORTED (all) |
|---|---|
| LLM answers directly | 1 |
| LLM answers directly with CoT | 1 |
| LLM facts → solver, baseline | 2 |
| LLM facts → solver, grounded | 0 |
| LLM facts → solver, loop | 2 |

## Exp 2: reading errors (Level 1)

| Mode | Mean F1 | Reading errors | Verdict-changing | Right verdict despite errors | Errors cancel out |
|---|---|---|---|---|---|
| baseline | 0.424 | 350 | 22 | 15 | 4 |
| grounded | 0.712 | 105 | 19 | 16 | 5 |
| loop | 0.702 | 112 | 27 | 17 | 7 |

## Exp 3: reasoning errors in proofs (Level 2)

0 Section 101 questions; 0 invalid responses; 0 proofs reach the right verdict with a real reasoning error.

First error types: none

## Every scenario, every method

| Scenario | Expected | Solver | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Facts→solver loop | Proof verdict | Proof |
|---|---|---|---|---|---|---|---|---|---|
| SCEN-BNS-001 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-002 | SUPPORTED | ✓ | ✓ | ✗ UNPARSEABLE | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-003 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-004 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | ✗ UNPARSEABLE | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-005 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ SUPPORTED | – | – |
| SCEN-BNS-006 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-007 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | ✗ UNPARSEABLE | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-008 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-009 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-010 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | – | – |
| SCEN-BNS-011 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-012 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✗ CONTRADICTED | ✓ | ✓ | – | – |
| SCEN-BNS-013 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✗ CONTRADICTED | ✓ | ✓ | – | – |
| SCEN-BNS-014 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-015 | CONFLICTING | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-016 | CONTRADICTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-017 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| SCEN-BNS-018 | SUPPORTED | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-019 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | – | – |
| SCEN-BNS-020 | CONTRADICTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-021 | MITIGATED_DEFENCE_APPLIED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-022 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-023 | MITIGATED_DEFENCE_APPLIED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ UNPARSEABLE | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| SCEN-BNS-024 | SUPPORTED | ✓ | ✓ | ✗ MITIGATED_DEFENCE_APPLIED | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | – | – |
| SCEN-BNS-025 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-001 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| HARD-002 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ UNPARSEABLE | ✓ | ✓ | ✓ | – | – |
| HARD-003 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – | – |
| HARD-004 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-005 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-006 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-007 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✗ SUPPORTED | ✓ | ✗ SUPPORTED | – | – |
| HARD-008 | CONFLICTING | ✓ | ✓ | ✓ | ✗ SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-009 | SUPPORTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-010 | SUPPORTED | ✓ | ✓ | ✗ UNPARSEABLE | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-011 | OUT_OF_SCOPE | ✓ | ✗ SUPPORTED | ✗ SUPPORTED | ✓ | ✓ | ✓ | – | – |
| HARD-012 | CONTRADICTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-013 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | – | – |
| HARD-014 | CONTRADICTED | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | – | – |
| HARD-015 | SUPPORTED | ✓ | ✗ CONTRADICTED | ✓ | ✓ | ✓ | ✓ | – | – |