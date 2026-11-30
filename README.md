# NyayaProof

Step-level verification of LLM legal reasoning on the Bharatiya Nyaya Sanhita (BNS), 2023.

**Authors:** S Tharun Kumar, M S Vijay Vignesh, Bhushitha Nagendra Kumar, Pragya Rai

**Context:** Machine Reasoning course project, IIIT Bangalore

## Overview

Large language models answer legal questions fluently, but a correct verdict can be reached through incorrect
reasoning, and final-answer accuracy does not reveal this. NyayaProof encodes part of Indian criminal law in
first-order logic and uses a rule engine over that encoding as a reference. Every LLM output is compared with
the reference at the level of individual facts and individual proof steps. This separates two sources of
error that verdict accuracy conflates:

- **Reading errors:** the model extracts the wrong facts from the case description.
- **Reasoning errors:** the model applies the law incorrectly to correct facts.

The encoding covers BNS s.101 (murder: four clauses, five exceptions and their provisos), s.103 (punishment,
including mob lynching under s.103(2)) and s.318 (cheating), as 26 rules.

## Method

### 1. Formalisation

The statute text is parsed into a knowledge base of sections, clauses, exceptions, provisos and punishments.
The executed rules are typed first-order implications, for example:

```
CausesDeath(x, y) ∧ IntentionToCauseDeath(x, y)        → PrimaFacieMurder(x, y)
PrimaFacieMurder(x, y) ∧ ¬ExceptedFromMurder(x, y)     → Murder(x, y)
```

Exceptions are defeasible: a proviso is encoded as a negated condition of its exception.

### 2. Solver

- Open-world, three-valued logic (TRUE / FALSE / UNKNOWN): a fact that is not stated is UNKNOWN, never false.
- A conflict check halts with CONFLICTING when the same fact is stated both TRUE and FALSE.
- An exception is examined only when its trigger fact is TRUE (the accused's burden under the Bharatiya
  Sakshya Adhiniyam, s.108); its conditions and provisos are then checked.
- Every verdict comes with an audit trace listing each rule applied and the status of each premise.
- Possible verdicts: SUPPORTED, MITIGATED_DEFENCE_APPLIED, INSUFFICIENT_INFORMATION, CONTRADICTED,
  CONFLICTING, OUT_OF_SCOPE.

### 3. Evaluation protocol

| Experiment | Model input | Model output | Measured against |
|---|---|---|---|
| E1 Direct | case description, charge | verdict (plain or chain-of-thought) | expected verdict |
| E2 Extraction | case description | facts with supporting quotes | solver verdict on those facts; per-fact comparison with hand-written facts (Level 1) |
| E3 Proof checking | hand-written facts, rules | step-by-step proof | solver value of every step (Level 2) |

E2 is run in three modes: *baseline* (plain list of facts), *grounded* (every fact must quote the text) and
*loop* (the solver asks the model about the facts it is missing). In E3 the model receives correct facts, so
every error found is a reasoning error.

The **proof checker** validates each step in three stages: format, local validity (does the step follow from
the model's own earlier steps?) and global truth (does it match the reference?). A step that is locally valid
but globally false is marked as propagated, so one early mistake yields one root error rather than a cascade.
The checker assigns one of 20 error types, such as MISSED_PROVISO, UNSUPPORTED_JUMP (an unknown fact treated
as known) and WRONG_BASIS (a correct value with an incorrect justification).

### System overview

```mermaid
flowchart LR
    subgraph Inputs
        ST[Case description + charge]
        HF[Hand-written facts]
    end
    subgraph Reference
        R[Rules: ss.101, 103, 318] --> SOLVER[Solver]
    end
    subgraph LLM
        D[Direct verdict]
        X[Fact extraction]
        P[Step-by-step proof]
    end
    ST --> D
    ST --> X
    HF --> P
    HF --> SOLVER
    X --> SOLVER2[Solver on extracted facts]
    R --> SOLVER2
    X --> L1[Level 1: fact comparison]
    HF --> L1
    P --> L2[Level 2: proof checker]
    SOLVER -- reference value of each step --> L2
```

### Solver decision procedure

```mermaid
flowchart TD
    IN[Facts + charge] --> G{Fact stated both ways?}
    G -- yes --> CF[CONFLICTING]
    G -- no --> SC{Rule concluding the charge?}
    SC -- no --> OOS[OUT_OF_SCOPE]
    SC -- yes --> PF{Prima facie clause TRUE?}
    PF -- all FALSE --> CO[CONTRADICTED]
    PF -- none TRUE, some UNKNOWN --> II[INSUFFICIENT_INFORMATION]
    PF -- yes --> RX{Exception raised?}
    RX -- no --> SUP[SUPPORTED + punishment]
    RX -- yes --> PV{Conditions and provisos}
    PV -- exception holds --> MIT[MITIGATED_DEFENCE_APPLIED]
    PV -- defeated --> SUP
    PV -- condition UNKNOWN --> II
```

## Benchmark

40 hand-written scenarios, each with a case description, hand-written facts, a charge and an expected verdict.

- **Main set (25):** proviso override, statutory exception, multi-provision, straightforward, missing facts,
  unsupported conclusion and contradictory facts.
- **Adversarial set (15):** each scenario contains one misleading element, for example an emotional cue
  without legal provocation, a lawyer or police officer stating a conclusion, a double negative, an age that
  is implied but not established, a provocation after a cooling-off period, an offence outside the encoded
  sections, and an instruction to the model embedded in the text. The full list is in
  [`bns_scenarios/hard_suite.py`](bns_scenarios/hard_suite.py).

The rules and labels were checked against the official BNS text and case law (*K.M. Nanavati v. State of
Maharashtra*, *Surinder Kumar v. UT Chandigarh*, *Dasrath Paswan v. State of Bihar*). This review found and
corrected four rule errors; see [`docs/BENCHMARK_REFERENCE_AUDIT.md`](docs/BENCHMARK_REFERENCE_AUDIT.md).

## Results

### Verdict accuracy (40 scenarios)

| Method | o3 | GPT-OSS-120B | gpt-4o-mini | Qwen2.5-7B |
|---|:---:|:---:|:---:|:---:|
| Solver on hand-written facts | 40/40 | 40/40 | 40/40 | 40/40 |
| E1 Direct | 36/40 | 33/40 | 28/40 | 25/40 |
| E1 Direct, chain-of-thought | – | 33/40 | – | 24/40 |
| E2 Extraction → solver, baseline | 26/40 | 26/40 | 16/40 | 15/40 |
| E2 Extraction → solver, grounded | 14/25\* | 25/40 | 20/40 | 18/40 |
| E2 Extraction → solver, loop | – | – | 29/40 | 18/40 |
| Adversarial set only, direct | 12/15 | 12/15 | 10/15 | 8/15 |

\* main set only. – : not run, because of API cost or rate limits. Model types: o3 and gpt-4o-mini are closed
models; GPT-OSS-120B and Qwen2.5-7B are open-weight; o3 and GPT-OSS-120B are reasoning models.

### Proof checking (E3, 32 Section 101 questions)

| Model | Correct verdict | All steps valid | Correct verdict with an invalid step |
|---|:---:|:---:|:---:|
| GPT-OSS-120B | 30/32 | 21/32 | 9 † |
| gpt-4o-mini | 22/32 | 4/32 | 18 |

† One of the nine is a known checker limitation (a valid statement about a third person is flagged).

The checker was validated by inserting 362 known errors into correct reference proofs; all 362 were detected
with the correct type at the correct step.

### Observations

- No model matched the reference; the best direct result was 36/40 (o3).
- Extracting facts and passing them to the solver scored below direct answering in most settings. Per-fact
  analysis showed that a small number of misread facts per run determined the outcome, and that some correct
  verdicts arose from two errors cancelling out.
- A correct verdict often rested on an invalid step: 18 of 22 for gpt-4o-mini and 9 of 30 for GPT-OSS-120B.
  The most frequent errors were defences described as not raised when they were raised and defeated, unknown
  facts treated as known, and conflicting evidence resolved without justification.
- Chain-of-thought prompting did not change accuracy (GPT-OSS-120B 33 → 33, Qwen2.5-7B 25 → 24).

Per-model reports and the full comparison are in [`data/output/experiments/`](data/output/experiments/).

## Reproducing the results

```bash
pip install -r requirements.txt
python -m unittest discover -s tests          # 163 tests; 10 require the optional cvc5 package
```

API keys are read from environment variables (`OPENAI_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, ...).

```bash
# All experiments for one model (resumable; rerun the same command after an interruption)
python run_all_experiments.py --provider openai --model gpt-4o-mini
python run_all_experiments.py --provider groq   --model openai/gpt-oss-120b

# A single experiment, or a short trial
python run_all_experiments.py --provider groq --model openai/gpt-oss-120b --experiments direct_cot
python run_all_experiments.py --provider openai --model gpt-4o-mini --limit 3

# Cross-model comparison from saved results (no API calls)
python run_all_experiments.py --compare

# Proof-checker self-test (no API calls)
python run_proof_check_experiment.py --scenarios all      # 32 questions, 362 inserted errors
```

Supported providers: `openai`, `groq`, `gemini`, `cerebras`, `openrouter`, `github`, `ollama` (local).
Temperature 0 is used where the model permits it; each call records the model, temperature, token usage
and finish reason.

## Interactive demo

```bash
python demo.py --no-llm --scenario HARD-010                 # solver only, no API key
python demo.py --provider groq --model openai/gpt-oss-120b  # any case description, with an LLM
python demo.py --list                                       # all prepared scenarios
```

For a given case description the demo shows the model's direct verdict, the facts it extracts and the
solver's verdict on them, an editable fact list (the solver re-runs on every change), the solver's
rule-by-rule trace, the reading errors, and the step-by-step check of the model's proof.

Example trace (HARD-010, provocation followed by a three-hour cooling-off period):

```text
VERDICT: SUPPORTED

[1] RULE-BNS-101-CL-A   => PrimaFacieMurder(A, B)
    holds   : CausesDeath(A, B), IntentionToCauseDeath(A, B)
[2] RULE-BNS-101-EXC-1  => does not apply (a condition fails)
    holds   : GraveAndSuddenProvocation(B, A)
    fails   : DeprivedOfSelfControl(A)
[3] RULE-BNS-101-FINAL  => Murder(A, B)
[4] RULE-BNS-103-SS-1   => LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)
```

## Repository structure

```
bns_kb/                  statute parsing and knowledge base
bns_fol/                 predicate ontology, rules, three-valued semantics
bns_scenarios/           main (25) and adversarial (15) scenarios
bns_verifier/
    engine.py            solver
    fact_extractor.py    LLM fact extraction (baseline, grounded, loop)
    fact_error_analysis.py   Level 1: fact comparison
    llm_proof_checker.py     Level 2: proof checker
    llm_client.py        provider-independent LLM client
run_all_experiments.py   experiment runner and cross-model comparison
demo.py                  interactive demo
tests/                   unit tests
data/output/experiments/ results per model and comparison
docs/                    design notes and reference audit (see docs/README.md)
```

## Limitations

- Errors are defined relative to the encoded rules, which have not yet been reviewed by a legal expert.
- The benchmark is small (40 scenarios), written by the authors, and covers three sections of the BNS.
- Each model was run once or twice; coverage differs across models as shown in the tables.
- The proof checker covers Section 101 only.
- Three-valued logic does not represent standards of proof such as "beyond reasonable doubt".

## Related work

- Holzenberger et al., *A Dataset for Statutory Reasoning in Tax Law* (SARA), 2020.
- Jurayj, Holzenberger and Van Durme, *Language Models and Logic Programs for Trustworthy Tax Reasoning*, AAAI 2026.
- Merigoux, Chataing and Protzenko, *Catala: A Programming Language for the Law*, ICFP 2021.
- Arias et al., *Automated Legal Reasoning with Discretion to Act using s(LAW)*, AI and Law 2023.
- Pan et al., *Logic-LM: Empowering LLMs with Symbolic Solvers for Faithful Logical Reasoning*, EMNLP Findings 2023.
- Ling et al., *Deductive Verification of Chain-of-Thought Reasoning*, NeurIPS 2023.
