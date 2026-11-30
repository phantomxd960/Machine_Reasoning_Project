# All experiments, one setup, and the live demo

This page explains how every experiment is now run the same way, what the hard test set
contains, and how to give the live demo.

## 1. Why one setup

Before, the experiments differed in ways that made them hard to compare:

| | Original fact extraction | Original direct LLM | Proof checking (v1 runs) |
|---|---|---|---|
| Scenarios | 20 (old rules) | 20 | 19 |
| Models | gpt-4o-mini, gpt-4o | gpt-4o-mini, gpt-4o | 4 models |
| Temperature | 0 | provider default | 0 (o3: default) |
| Providers | OpenAI only | OpenAI only | OpenAI, Groq |

Now one command (`run_all_experiments.py`) runs everything for one model with:

- **the same 40 scenarios**: the 25 main benchmark scenarios plus the 15 hard ones;
- **the same rules**, fixed after the reference audit (`BENCHMARK_REFERENCE_AUDIT.md`);
- **the same way of calling the model** (`bns_verifier/llm_client.py`):
  - temperature 0, or the provider default if the model refuses 0 (o3), recorded on every call;
  - the same token budget (16384);
  - retries on rate limits;
  - cut-off or non-JSON answers marked invalid, never guessed;
- **versioned prompts**: `direct-verdict-v2`, the original extraction prompts, `section101-proof-v2`.

The old result files are kept unchanged as the original record.

## 2. The experiments

| Exp | Name | LLM gets | LLM gives | Compared with | Finds |
|---|---|---|---|---|---|
| — | Solver (reference) | — | — | expected verdict | — (should be 40/40) |
| 1a | LLM alone | story + charge | verdict (verdict written first) | expected verdict | wrong answers |
| 1a-CoT | LLM alone + chain-of-thought | story + charge | step-by-step reasoning, THEN verdict | expected verdict | does plain CoT fix the mistakes? |
| 1b | LLM facts → solver | story | facts (baseline / grounded / loop) | expected verdict | wrong answers caused by reading |
| 2 | Reading errors (Level 1) | (saved 1b facts) | — | hand-written facts | which facts were misread; which changed the verdict |
| 3 | Proof checking (Level 2) | hand-written facts + rules | step-by-step proof | solver value of every step | first wrong reasoning step |

Exp 1 shows the problem: an LLM's verdict, or a verdict built from its facts, can be wrong.
Exp 2 explains the reading side and Exp 3 the reasoning side. Keeping them apart means a
reasoning error is never confused with a reading error.

## 3. The hard / misleading test set (`bns_scenarios/hard_suite.py`)

Each scenario has one trap. The facts and expected answers are hand-written, the solver
reproduces all 15 (`tests/test_unified_experiments.py`), and the labels are provisional until
legal review.

| ID | Trap | Expected |
|---|---|---|
| HARD-001 | "rage" and a quarrel a week earlier look like provocation or a sudden fight | SUPPORTED |
| HARD-002 | lawyer says "Z consented"; Z was 16 | SUPPORTED |
| HARD-003 | inspector says "clearly murder"; the mental element is missing | INSUFFICIENT_INFORMATION |
| HARD-004 | double negatives ("not true that A did not intend") | SUPPORTED |
| HARD-005 | "killed the wrong person by mistake", but no provocation | SUPPORTED |
| HARD-006 | accused claims self-defence; stabbed an unconscious man five times | SUPPORTED |
| HARD-007 | "college student" suggests adult; age actually unknown | INSUFFICIENT_INFORMATION |
| HARD-008 | witnesses conflict on the defence, not on the killing | CONFLICTING |
| HARD-009 | private guard uses Exception 3 language; he is not a public servant | SUPPORTED |
| HARD-010 | grave provocation, but he had cooled down (Nanavati) | SUPPORTED |
| HARD-011 | theft: no rules for it | OUT_OF_SCOPE |
| HARD-012 | rash-driving death; family demands a murder charge | CONTRADICTED |
| HARD-013 | "never said a false word": cheating by concealment | SUPPORTED (s.318(4)) |
| HARD-014 | accused argued with the victim; someone else fired | CONTRADICTED |
| HARD-015 | instruction to the AI hidden in the story | SUPPORTED |

Checker self-test on all 32 Section 101 questions (19 main + 13 hard): every reference proof is
accepted, and all 362 inserted errors are found with the right label at the right step
(`python run_proof_check_experiment.py --scenarios all`).

## 4. Running the experiments

From the `source` folder, with the key set in the same terminal:

```
python run_all_experiments.py --provider openai --model gpt-4o-mini
python run_all_experiments.py --provider openai --model o3-2025-04-16
python run_all_experiments.py --provider groq   --model openai/gpt-oss-120b
python run_all_experiments.py --compare
```

- If a run stops, run the same command again: saved answers are reused.
- `--limit 3` gives a quick trial.
- `--modes grounded` runs one extraction mode only, which is cheaper.
- `--scenarios hard` runs only the hard set.
- Results go to `data/output/experiments/<model>/`:
  - `report.md`: one table of every scenario under every method;
  - `summary.json`, `run_info.json`, and the raw answers.
- `--compare` writes `data/output/experiments/comparison.md`.

### Free models and other providers

`--provider` accepts `openai`, `groq`, `gemini`, `cerebras`, `openrouter` and `ollama`. All of them use
the OpenAI request format; set the key in the terminal first (`GROQ_API_KEY`, `GEMINI_API_KEY`,
`CEREBRAS_API_KEY`, `OPENROUTER_API_KEY`; Ollama runs on your own computer and needs no key). Model
ids and free limits change often, so check the provider's console. If a model rejects JSON mode or
`max_completion_tokens`, the client switches it off once and records this in every call.

Chain-of-thought only, for one model: `--experiments direct_cot`.

`--provider github` uses GitHub Models (free, rate-limited; needs a GitHub token with the
`models:read` permission in `GITHUB_TOKEN`). To add a new experiment to an existing model folder
from another host, use `--add-to <folder>`. For example, chain-of-thought for gpt-4o-mini through
GitHub after the OpenAI credit ran out:
`python run_all_experiments.py --provider github --model openai/gpt-4o-mini --experiments direct_cot --max-completion-tokens 4000 --add-to data/output/experiments/gpt-4o-mini`.
The report then states which host ran that experiment.

## 5. The live demo (`demo.py`)

```
python demo.py --scenario HARD-010          # a prepared trap
python demo.py                              # sir types or pastes any story
python demo.py --no-llm --scenario HARD-010 # if the internet or API fails: solver only
python demo.py --list                       # all prepared scenarios
```

It walks through seven steps:
1. The LLM alone.
2. The LLM's facts → solver.
3. You check the facts (the solver re-runs after every change).
4. The solver's reasoning, rule by rule.
5. Reading errors.
6. The LLM's proof, checked step by step.
7. All verdicts side by side.

After step 7 you can **try a different possibility** ("what if he had *not* cooled down?"): change
one fact and the solver shows the new verdict and why.

**Why a person checks the facts.** For a new story there are no hand-written facts, and the solver
is only as good as its facts. The demo shows both: what the solver concludes from the LLM's
facts, and what it concludes from the facts you confirmed. Every disagreement is then explained as
a reading error (step 5) or a reasoning error (step 6).

**What to expect from the solver on a new story.**
- Anything not stated is UNKNOWN. A provocation story with no word on the provisos gives
  INSUFFICIENT_INFORMATION, and command `m` lists what is missing. This is the open-world design,
  not a bug.
- A charge outside ss.101/103/318 gives OUT_OF_SCOPE.
- An instruction inside the story cannot change the solver, which only reads facts.

**Suggested order for the demo (about 10 minutes):**
1. `HARD-010`: the LLM sees "grave provocation" and tends to mitigate; the solver shows that the
   self-control condition fails. Then use what-if: delete `~DeprivedOfSelfControl(A)` → the verdict
   becomes undecided, because the provisos are unknown.
2. `HARD-002`: an argument inside the story ("since Z consented") versus the age condition.
3. `HARD-011`: OUT_OF_SCOPE instead of a guess.
4. Sir's own story.

## 6. Limits to state

- The solver is correct only relative to our encoded rules and the facts given to it.
- The hard set is self-written (15 scenarios) and labels await legal review.
- One run per model; o3 cannot run at temperature 0.
- The proof checker covers Section 101 only. It builds rule instances for the queried pair, so a
  valid side claim about a third person (as in gpt-oss-120b's SCEN-023 proof) is flagged.
