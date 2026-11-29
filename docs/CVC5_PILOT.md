# cvc5 pilot: Section 101 clause (a)

The next isolated experiment is documented in [EXCEPTION5_SPECIFICATION.md](EXCEPTION5_SPECIFICATION.md).

This optional backend tests the project's existing prima facie rule, not final
murder liability or the legal completeness of Section 101. The main engine is unchanged.

## Exact model

For one explicit actor pair, D is CausesDeath, I is IntentionToCauseDeath, and Q is
PrimaFacieMurder. The sole rule is `(D AND I) -> Q`, not an equivalence. Evidence
asserts positive or negative D/I literals. Missing evidence asserts nothing.
Only these predicates for the selected pair are accepted; unrelated facts, derived
conclusions, malformed literals and facts about other pairs are rejected.

1. Check consistency of the rule and evidence. UNSAT means CONFLICTING; stop.
2. Check the same assumptions plus NOT Q. UNSAT means SUPPORTED.
3. Otherwise check the assumptions plus Q. UNSAT means REFUTED.
4. If both alternatives are SAT, return UNDETERMINED with opposite model witnesses.
5. If a required decision is unknown, return INCONCLUSIVE rather than a guessed verdict.

With this restricted input language, REFUTED is intentionally unreachable: false
antecedents do not imply NOT Q. The branch is retained to make the classification
procedure explicit. No defence-absence assumptions are inserted.

## Installation and execution

Use Python 3.12 (the tested runtime) and preferably a project virtual environment:

```console
python -m pip install -r requirements-cvc5.txt
python run_cvc5_pilot.py
python -m unittest discover -s tests -v
```

cvc5 1.3.2 is pinned to the version used in this experiment. The local audit used
an isolated `.pilot_deps` directory with that directory on PYTHONPATH; it is ignored
by Git. On this Windows host, that installed directory is readable by the normal
user but not the sandbox account, so the actual backend tests ran outside the sandbox.
Without cvc5, optional backend tests are explicitly skipped; passing a run with
skips is not evidence that the backend was tested.

The runner writes `data/output/cvc5_pilot/results.json`, standalone SMT-LIB inputs,
and Alethe proofs for UNSAT checks. It overwrites only named pilot output files.
The generated JSON records the actual cvc5 version and separate check flags.

## What is independently checked

- An exhaustive reference enumerates all eight valuations of D, I and Q using
  Python Boolean operations, without calling cvc5 or using the SMT compiler.
- Tests compare cvc5 with this reference for all 16 subsets of the four possible
  evidence literals. These include both signs of a fact and both facts absent.
- `pilot_proof_checker.py` parses the emitted Alethe subset, requires every proof
  assumption to be authorized by the rule/evidence/query, checks every step as a
  semantic consequence over the eight valuations, and requires a final empty clause.
  It uses no cvc5 calls. Unknown constructs and proof holes fail closed.
- Tests reject certificates/proofs with tampered conclusions, unauthorized
  assumptions, missing evidence, or unsupported proof rules. They also check
  spacing, actor renaming, duplicate facts, and input-order invariance.

This is a small **semantic proof checker for a Boolean subset**, not a general
Alethe implementation, Carcara run, Lean theorem, or formally verified Python
checker. Its trust boundary includes Python, the evidence parser, and the manually
written interpretation of the one rule. Exhaustive validation of this finite
experiment does not prove correctness of a future general rule compiler.

## Observed results

| Evidence | Result |
|---|---|
| Death and intention true | SUPPORTED; exported proof independently checked |
| Death true, intention missing | UNDETERMINED; models for Q and NOT Q |
| Death true, intention false | UNDETERMINED; no denial-of-antecedent inference |
| Death true and false | CONFLICTING; inconsistency proof independently checked |
| No evidence | UNDETERMINED |

All 72 tests passed in the cvc5-enabled run, including all 16 evidence subsets
inside the exhaustive test. There were no skips in that run.

## Decision and next experiment

cvc5 passes this narrow consistency/entailment/proof-export experiment. It is a
viable candidate, not yet an approved replacement for the full engine. There is
no scaling benchmark and no multi-actor or quantified reasoning here.

Next, specify one exception policy and its expected behavior with unknown facts
before encoding it. Test how the default policy differs from classical implication.
Extend the proof checker or integrate a supported general checker only when the
expanded proof language requires it. Independent legal review remains necessary.

References: [cvc5 Python Solver API](https://cvc5.github.io/docs/cvc5-1.3.2/api/python/base/solver.html)
and [Alethe proof output](https://cvc5.github.io/docs/cvc5-1.3.2/proofs/output_alethe.html).
