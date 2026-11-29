# Two-level error detection

| Level | LLM receives | LLM outputs | Compared against | Detects |
|---|---|---|---|---|
| 1. Reading | the story + allowed predicates | facts | the hand-written facts | reading errors |
| 2. Reasoning | the hand-written facts + Section 101 rules | a step-by-step proof | the solver's value for every step | reasoning errors |

The two levels use different inputs on purpose. Level 2 never sees LLM-extracted facts,
so its errors are pure reasoning errors. Level 1 never asks the LLM to reason, so its
errors are pure reading errors.

The solver (`bns_verifier/engine.py`, mirrored by `llm_proof_checker.py`) is the
**reference oracle**: it says what follows from the hand-written facts under the
project's formal rules. "Error" means a departure from that, not a legal error. The
rules themselves are a draft formalisation.

## Level 1: reading errors

`bns_verifier/fact_error_analysis.py` compares each extracted fact with the hand-written
facts and labels every difference:

| Label | Meaning |
|---|---|
| FABRICATED_FACT | States a fact the scenario does not state |
| CONCLUSION_AS_FACT | States a rule conclusion (e.g. Deceives) as if read in the text |
| MISSED_FACT | Leaves out a stated fact |
| WRONG_POLARITY | Right fact, opposite truth value |
| CONFLICT_COLLAPSED | Stated both ways, only one side extracted |
| INVENTED_CONFLICT | Extracted both ways, stated only one way |
| WRONG_PREDICATE | Stated fact written with a different predicate (same people) |
| WRONG_ARGUMENTS | Right predicate, wrong or swapped people |
| WRONG_CONSTANT | Right predicate and people, different constant name |

For every error, the engine is rerun with **that one error repaired**:
- **verdict-changing**: the repair alone changes the verdict
- **cancelling errors**: the verdict is right, yet one repair breaks it, so two errors
  cancel out (the verdict was right by luck)

### Results on the saved real runs (GPT-4o-mini and GPT-4o, 20 scenarios)

These are the project's existing live extraction runs (`data/output/fact_extraction_eval*.json`),
re-analysed. The recomputed verdicts match the saved ones in every case (tested).

| Model | Mode | Verdict correct | Unsafe convictions | Reading errors | Verdict-changing | Right verdict despite errors | ...errors cancel out |
|---|---|---|---|---|---|---|---|
| gpt-4o-mini | baseline | 9/20 | 0 | 88 | 10 | 8 | 1 |
| gpt-4o-mini | grounded | 10/20 | 0 | 40 | 7 | 9 | 2 |
| gpt-4o-mini | loop | 15/20 | 0 | 62 | 11 | 14 | 4 |
| gpt-4o | baseline | 10/20 | 0 | 38 | 10 | 8 | 1 |
| gpt-4o | grounded | 12/20 | 1 | 26 | 7 | 9 | 0 |
| gpt-4o | loop | 13/20 | 2 | 35 | 9 | 11 | 0 |

What this shows:
- **A correct verdict rarely means correct facts.** In GPT-4o-mini loop mode, 14 of the 15
  correct verdicts were reached from facts containing reading errors, and 4 were right only
  because two errors cancelled out. Example, SCEN-BNS-008: the model invented a sudden fight
  (raising Exception 4) and invented cruelty (which defeats Exception 4).
- **Few errors decide the verdict.** Most reading errors are harmless extras or omissions.
  About 7–11 per run actually change the verdict, so counting all errors equally (as
  precision and recall do) hides what matters.
- **Error types differ by model.** Only GPT-4o collapsed the witness conflict (SCEN-BNS-015)
  and produced unsafe convictions. GPT-4o-mini's verdict-changing errors are mostly missed
  facts and wrong polarity.

## Level 2: reasoning errors

See [LLM_PROOF_CHECKING.md](LLM_PROOF_CHECKING.md). The proof checker is ready and
self-tested (225/225 inserted errors found with the correct label and step), but **no live
LLM proofs have been checked yet**: run it with your API key.

## Running

```console
# Level 1 on the saved real runs (no API calls)
python run_two_level_evaluation.py

# Level 2 live (19 calls), then both levels in one report
python run_proof_check_experiment.py --live --provider groq
python run_two_level_evaluation.py --proof-results data/output/proof_check_groq_live/results.json

# A new Level 1 extraction run with another model (uses the existing extractor)
python run_two_level_evaluation.py --live-extraction --provider groq --model openai/gpt-oss-20b
```

The report is written to `data/output/two_level_eval/report.md`. It includes a side-by-side
table of both levels for each Section 101 scenario.

## Limits

- 20 self-authored scenarios; hand-written facts are the reference, not legally validated.
- The pairing behind WRONG_PREDICATE / WRONG_ARGUMENTS / WRONG_CONSTANT is a heuristic
  (a missed and an invented fact about the same people). Check the listed atoms.
- Verdict impact is measured one repair at a time; interactions beyond pairs are not separated.
- The live Groq option for new extraction runs uses JSON-object mode through the existing
  extractor; some Groq models reject that mode. OpenAI is the tested path.
- The saved runs were made by the project authors; their prompts are in
  `bns_verifier/fact_extractor.py`. Rerunning will not reproduce them exactly.
