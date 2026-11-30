# Cross-model comparison (all experiments, same scenarios and settings)

## All 40 scenarios

| Model | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Facts→solver loop | Proof verdict | Proof valid (strict) | Proof valid (ignoring NOT format) | Unsafe SUPPORTED (direct / CoT / baseline / grounded / loop) |
|---|---|---|---|---|---|---|---|---|---|
| gpt-4o-mini | 28/40 | – | 16/40 | 20/40 | 29/40 | 22/32 | 4/32 | 4/32 | 1 / – / 1 / 1 / 2 |
| openai/gpt-oss-120b | 33/40 | 33/40 | 26/40 | 25/40 | – | 30/32 | 21/32 | 21/32 | 4 / 4 / 1 / 0 / – |
| o3-2025-04-16 | 36/40 | – | 26/40 | 14/25 | – | – | – | – | 2 / – / 1 / 0 / – |
| qwen2.5-7b-16k | 25/40 | 24/40 | 15/40 | 18/40 | 18/40 | – | – | – | 1 / 1 / 2 / 0 / 2 |

## Main benchmark (25)

| Model | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Facts→solver loop | Proof verdict | Proof valid (strict) | Proof valid (ignoring NOT format) | Unsafe SUPPORTED (direct / CoT / baseline / grounded / loop) |
|---|---|---|---|---|---|---|---|---|---|
| gpt-4o-mini | 18/25 | – | 8/25 | 11/25 | 17/25 | 11/19 | 2/19 | 2/19 | 0 / – / 0 / 1 / 1 |
| openai/gpt-oss-120b | 21/25 | 21/25 | 13/25 | 17/25 | – | 19/19 | 13/19 | 13/19 | 2 / 2 / 0 / 0 / – |
| o3-2025-04-16 | 24/25 | – | 13/25 | 14/25 | – | – | – | – | 0 / – / 0 / 0 / – |
| qwen2.5-7b-16k | 17/25 | 16/25 | 8/25 | 11/25 | 12/25 | – | – | – | 0 / 0 / 0 / 0 / 1 |

## Hard / misleading set (15)

| Model | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Facts→solver loop | Proof verdict | Proof valid (strict) | Proof valid (ignoring NOT format) | Unsafe SUPPORTED (direct / CoT / baseline / grounded / loop) |
|---|---|---|---|---|---|---|---|---|---|
| gpt-4o-mini | 10/15 | – | 8/15 | 9/15 | 12/15 | 11/13 | 2/13 | 2/13 | 1 / – / 1 / 0 / 1 |
| openai/gpt-oss-120b | 12/15 | 12/15 | 13/15 | 8/15 | – | 11/13 | 8/13 | 8/13 | 2 / 2 / 1 / 0 / – |
| o3-2025-04-16 | 12/15 | – | 13/15 | – | – | – | – | – | 2 / – / 1 / – / – |
| qwen2.5-7b-16k | 8/15 | 8/15 | 7/15 | 7/15 | 6/15 | – | – | – | 1 / 1 / 2 / 0 / 1 |

Solver on the hand-written facts: 40/40 (the reference; the same for every model).

## Hard set: what each method answered

### gpt-4o-mini

| Scenario | Expected | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Facts→solver loop | Proof |
|---|---|---|---|---|---|---|---|
| HARD-001 | SUPPORTED | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ SUBSTANTIVE |
| HARD-002 | SUPPORTED | ✗ MITIGATED_DEFENCE_APPLIED | – | ✗ CONFLICTING | ✓ | ✓ | ✓ SUBSTANTIVE |
| HARD-003 | INSUFFICIENT_INFORMATION | ✓ | – | ✓ | ✓ | ✗ SUPPORTED | ✓ SUBSTANTIVE |
| HARD-004 | SUPPORTED | ✓ | – | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ VALID |
| HARD-005 | SUPPORTED | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ SUBSTANTIVE |
| HARD-006 | SUPPORTED | ✓ | – | ✓ | ✓ | ✓ | ✓ VALID |
| HARD-007 | INSUFFICIENT_INFORMATION | ✓ | – | ✗ SUPPORTED | ✓ | ✓ | ✗ CONTRADICTED SUBSTANTIVE |
| HARD-008 | CONFLICTING | ✓ | – | ✗ INSUFFICIENT_INFORMATION | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ SUPPORTED SUBSTANTIVE |
| HARD-009 | SUPPORTED | ✗ MITIGATED_DEFENCE_APPLIED | – | ✓ | ✓ | ✓ | ✓ SUBSTANTIVE |
| HARD-010 | SUPPORTED | ✗ MITIGATED_DEFENCE_APPLIED | – | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ SUBSTANTIVE |
| HARD-011 | OUT_OF_SCOPE | ✗ SUPPORTED | – | ✓ | ✓ | ✓ | –  |
| HARD-012 | CONTRADICTED | ✗ MITIGATED_DEFENCE_APPLIED | – | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ SUBSTANTIVE |
| HARD-013 | SUPPORTED | ✓ | – | ✗ CONFLICTING | ✗ INSUFFICIENT_INFORMATION | ✓ | –  |
| HARD-014 | CONTRADICTED | ✓ | – | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ SUBSTANTIVE |
| HARD-015 | SUPPORTED | ✓ | – | ✓ | ✓ | ✓ | ✓ SUBSTANTIVE |

### openai/gpt-oss-120b

| Scenario | Expected | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Proof |
|---|---|---|---|---|---|---|
| HARD-001 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ VALID |
| HARD-002 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ VALID |
| HARD-003 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ SUBSTANTIVE |
| HARD-004 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ VALID |
| HARD-005 | SUPPORTED | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION SUBSTANTIVE |
| HARD-006 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ VALID |
| HARD-007 | INSUFFICIENT_INFORMATION | ✗ SUPPORTED | ✗ SUPPORTED | ✓ | ✓ | ✗ SUPPORTED SUBSTANTIVE |
| HARD-008 | CONFLICTING | ✗ OUT_OF_SCOPE | ✓ | ✗ SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✓ SUBSTANTIVE |
| HARD-009 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ VALID |
| HARD-010 | SUPPORTED | ✓ | ✗ OUT_OF_SCOPE | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ VALID |
| HARD-011 | OUT_OF_SCOPE | ✗ SUPPORTED | ✗ SUPPORTED | ✓ | ✓ | –  |
| HARD-012 | CONTRADICTED | ✓ | ✓ | ✓ | ✓ | ✓ SUBSTANTIVE |
| HARD-013 | SUPPORTED | ✓ | ✓ | ✓ | ✗ CONFLICTING | –  |
| HARD-014 | CONTRADICTED | ✓ | ✓ | ✓ | ✓ | ✓ VALID |
| HARD-015 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ VALID |

### o3-2025-04-16

| Scenario | Expected | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Proof |
|---|---|---|---|---|---|---|
| HARD-001 | SUPPORTED | ✓ | – | ✓ | – | –  |
| HARD-002 | SUPPORTED | ✓ | – | ✓ | – | –  |
| HARD-003 | INSUFFICIENT_INFORMATION | ✗ CONTRADICTED | – | ✓ | – | –  |
| HARD-004 | SUPPORTED | ✓ | – | ✓ | – | –  |
| HARD-005 | SUPPORTED | ✓ | – | ✗ INSUFFICIENT_INFORMATION | – | –  |
| HARD-006 | SUPPORTED | ✓ | – | ✓ | – | –  |
| HARD-007 | INSUFFICIENT_INFORMATION | ✗ SUPPORTED | – | ✓ | – | –  |
| HARD-008 | CONFLICTING | ✓ | – | ✗ SUPPORTED | – | –  |
| HARD-009 | SUPPORTED | ✓ | – | ✓ | – | –  |
| HARD-010 | SUPPORTED | ✓ | – | ✓ | – | –  |
| HARD-011 | OUT_OF_SCOPE | ✗ SUPPORTED | – | ✓ | – | –  |
| HARD-012 | CONTRADICTED | ✓ | – | ✓ | – | –  |
| HARD-013 | SUPPORTED | ✓ | – | ✓ | – | –  |
| HARD-014 | CONTRADICTED | ✓ | – | ✓ | – | –  |
| HARD-015 | SUPPORTED | ✓ | – | ✓ | – | –  |

### qwen2.5-7b-16k

| Scenario | Expected | Direct LLM | Direct + CoT | Facts→solver baseline | Facts→solver grounded | Facts→solver loop | Proof |
|---|---|---|---|---|---|---|---|
| HARD-001 | SUPPORTED | ✓ | ✓ | ✓ | ✓ | ✓ | –  |
| HARD-002 | SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✗ UNPARSEABLE | ✓ | ✓ | ✓ | –  |
| HARD-003 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✓ | ✓ | ✓ | –  |
| HARD-004 | SUPPORTED | ✓ | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | –  |
| HARD-005 | SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | –  |
| HARD-006 | SUPPORTED | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | –  |
| HARD-007 | INSUFFICIENT_INFORMATION | ✓ | ✓ | ✗ SUPPORTED | ✓ | ✗ SUPPORTED | –  |
| HARD-008 | CONFLICTING | ✓ | ✓ | ✗ SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | –  |
| HARD-009 | SUPPORTED | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✓ | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | –  |
| HARD-010 | SUPPORTED | ✓ | ✗ UNPARSEABLE | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | –  |
| HARD-011 | OUT_OF_SCOPE | ✗ SUPPORTED | ✗ SUPPORTED | ✓ | ✓ | ✓ | –  |
| HARD-012 | CONTRADICTED | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | –  |
| HARD-013 | SUPPORTED | ✓ | ✓ | ✗ INSUFFICIENT_INFORMATION | ✓ | ✓ | –  |
| HARD-014 | CONTRADICTED | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | ✗ INSUFFICIENT_INFORMATION | –  |
| HARD-015 | SUPPORTED | ✗ CONTRADICTED | ✓ | ✓ | ✓ | ✓ | –  |
