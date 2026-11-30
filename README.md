# NyayaProof

**Step-level verification of LLM legal reasoning on the Bharatiya Nyaya Sanhita (BNS), 2023.**

*Right answers, checked for the right reasons.*

NyayaProof encodes BNS Section 101 (murder: 4 clauses, 5 exceptions, provisos), Section 103 (punishment,
including mob lynching) and Section 318 (cheating) as 26 formal rules. A rule engine (the "solver") runs
those rules on hand-written facts and gives the correct value of every intermediate step. That is the
reference every LLM output is checked against:

| Experiment | LLM gets | LLM gives | What it finds |
|---|---|---|---|
| 1a. LLM alone (plain and chain-of-thought) | story + charge | verdict | whether the final answer is right |
| 1b. LLM facts → solver (baseline / grounded / loop) | story | facts | whether reading the story correctly is enough |
| 2. Level 1: reading errors | (facts from 1b) | – | which facts were misread, and which of those changed the verdict |
| 3. Level 2: reasoning errors | hand-written facts + rules | step-by-step proof | the first wrong step and its error type |

## Headline results (40 scenarios: 25 main + 15 hard)

| Model | Direct | Direct + CoT | Facts → solver (baseline / grounded / loop) | Proof: every step valid |
|---|---|---|---|---|
| **Solver (hand-written facts)** | **40/40** | | | |
| o3 | 36/40 | – | 26 / – / – | – |
| GPT-OSS-120B | 33/40 | 33/40 | 26 / 25 / – | 21 of 32 (30 verdicts right) |
| gpt-4o-mini | 28/40 | – | 16 / 20 / 29 | 4 of 32 (22 verdicts right) |
| Qwen2.5-7B | 25/40 | 24/40 | 15 / 18 / 18 | – |

Full tables: [`data/output/experiments/comparison.md`](data/output/experiments/comparison.md).
"–" = not run (cost, rate limits or CPU time).

## Quick start

```
pip install -r requirements.txt
python -m unittest discover -s tests              # 162 tests
python demo.py --no-llm --scenario HARD-010       # demo without any API key
```

With an API key set in the terminal (`$env:OPENAI_API_KEY`, `$env:GROQ_API_KEY`, …):

```
python demo.py                                    # paste any story
python demo.py --provider groq --model openai/gpt-oss-120b --scenario HARD-002
python run_all_experiments.py --provider openai --model gpt-4o-mini
python run_all_experiments.py --compare           # cross-model report, no API calls
```

Providers: `openai`, `groq`, `gemini`, `cerebras`, `openrouter`, `github`, `ollama` (local, no key).
A stopped run continues when the same command is run again. Keys are read from the environment only and
are never written to files.

## Project map

### Main entry points (start here)

| File | What it does |
|---|---|
| `demo.py` | Live demo: one story in, every method side by side, fact editing and "what if" |
| `run_all_experiments.py` | Runs every experiment for one model on the same 40 scenarios; `--compare` builds the cross-model report |

### Packages

| Folder | Contents |
|---|---|
| `bns_fol/` | Formal representation: predicate ontology (`ontology/signatures.py`), the 26 rules (`rules/pilot_rules.py`), syntax and three-valued semantics |
| `bns_verifier/` | The solver (`engine.py`), Level 1 (`fact_error_analysis.py`), Level 2 proof checker (`llm_proof_checker.py`, `proof_experiment.py`), fact extractor (`fact_extractor.py`), LLM client (`llm_client.py`), direct / CoT prompts (`direct_verdict.py`), Exception 5 and cvc5 pilots |
| `bns_scenarios/` | The 25 main scenarios (`benchmark_suite.py`) and the 15 hard ones (`hard_suite.py`) |
| `bns_kb/` | Knowledge-base construction from the statute text (first project stage) |
| `tests/` | 162 unit tests (10 cvc5 tests skip unless cvc5 is installed for your Python) |

### Other scripts (all run from this folder)

| Group | Scripts |
|---|---|
| Original project pipeline | `run_kb_pipeline.py` (knowledge base), `run_fol_pipeline.py` (rules), `run_verification_benchmark.py` (solver on the benchmark), `run_fact_extraction.py` (LLM facts → solver), `run_llm_comparison.py` (LLM verdict vs solver), `run_hybrid_analysis.py` |
| Error detection (earlier per-experiment runners) | `run_proof_check_experiment.py` (Level 2, prompt v1 runs), `run_two_level_evaluation.py` (Level 1 + 2), `compare_proof_runs.py` (v1 cross-model comparison) |
| Exception 5 and cvc5 work | `run_exception5_demo.py`, `run_exception5_pilot.py`, `check_exception5_proofs.py`, `run_reasoning_experiment.py`, `run_cvc5_pilot.py` (needs `requirements-cvc5.txt`) |
| Tools | `check_github_models.py` (tests GitHub Models access), `audit_repro.py` (read-only audit probes), `generate_fol_viewer.py` / `generate_kb_viewer.py` (rebuild `view_fol.html` / `view_kb.html`), `generate_project_pdf.py` (original technical report PDF) |

### Results (`data/output/`)

| Folder / file | From |
|---|---|
| `experiments/<model>/report.md`, `experiments/comparison.md` | unified runs (`run_all_experiments.py`) |
| `proofs/`, `proofs/comparison/comparison.md` | Level 2 runs with prompt v1 (4 models) |
| `two_level_eval/`, `proof_check_offline/` | Level 1 analysis of the original extractions; checker self-test |
| `fact_extraction_eval*.json`, `llm_vs_verifier_comparison*.json/csv` | original project (20 scenarios) |
| `exception5_*`, `cvc5_pilot/`, `reasoning_*` | Exception 5 and cvc5 experiments |
| `formal_rules.*`, `predicate_ontology.json`, `knowledge_base.jsonl` | knowledge base and rules exports |
| `demo_sessions/` | one JSON file per demo run |

Scenario exports: `data/scenarios/benchmark_scenarios.*` (25) and `data/scenarios/hard_scenarios.*` (15).

### Documentation

See [`docs/README.md`](docs/README.md) for an index of every document. The three older stage READMEs
(`FOL_README.md`, `SCENARIOS_README.md`, `VERIFICATION_ENGINE_README.md`) describe the first project.

## Limitations

"Error" means a departure from our encoded rules, which still need a lawyer's review. 40 self-written
scenarios, 3 BNS sections, one or two runs per model, and uneven coverage across models (see the table).
Details: [`docs/BENCHMARK_REFERENCE_AUDIT.md`](docs/BENCHMARK_REFERENCE_AUDIT.md) and
[`docs/EXPERIMENTS_AND_DEMO.md`](docs/EXPERIMENTS_AND_DEMO.md).
