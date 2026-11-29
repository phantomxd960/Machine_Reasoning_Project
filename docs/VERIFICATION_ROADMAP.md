# Verification milestone 1: inference regression fixes

Follow-up: [the isolated cvc5 pilot](CVC5_PILOT.md) validates one finite implication
and independently checks its Boolean proof subset. It does not complete the
general formal-verification milestones below.

The subsequent [Exception 5 draft specification](EXCEPTION5_SPECIFICATION.md)
implements explicit four-state evidence aggregation and Section 28 invalidation
branches. It preserves conflicts and separates checklist output from offence and
burden decisions. Its integer/ITE proof exports now pass a mandatory independent
subset checker, with offline replay and tampering tests. The checker is not
formally verified, and the draft legal interpretation remains unvalidated.

This milestone fixes independently reproduced implementation errors. It does **not**
establish formal verification or certify the legal interpretation of the rules.
The source baseline is commit `e57ed64dc5991ed91771e22ebae8d238016d7d61`.

## Current contract

- Input is a positive ground query and explicitly supplied scenario facts.
- Negative queries return `OUT_OF_SCOPE`; they are never evaluated as positive queries.
  Negative rule conclusions are rejected at engine construction pending signed-query semantics.
- Unstated atoms are UNKNOWN. Explicit negative premises require false evidence.
- A fact insertion cannot overwrite an opposite established valuation. Derived conflicts
  return `CONFLICTING`, with both sources identified, and no sanctions.
- Final offence rules conclude only when **every** premise evaluates TRUE.
- Candidate binding search is no longer silently truncated at 256. The configurable
  `binding_limit` defaults to 10,000; exceeding it returns `RESOURCE_LIMIT` with no sanctions.
  This is a per-rule binding budget, not a wall-clock or process-memory limit.
- Strict queries saturate their explicit rule dependencies to a fixpoint. Head-only
  variables range over the finite active domain of query, fact, and rule constants.
  Unseeded recursive dependencies do not produce facts. OFFENCE_FINAL rules are excluded
  from this closure because they use the separate defence/default procedure.
- Failed unification never falls back to an unrestricted variable assignment.
- The extraction layer rejects the reproduced positive-intent/negative-evidence case
  and requires clarification answers to match the asked ground atom, including actor order.

The existing default policy for offences remains: an exception that is not raised is
treated as absent. This is an assumption of the implementation, not a result proved
from open-world semantics. No legal endorsement of that policy is implied.

`CONTRADICTED` is retained for compatibility with the original benchmark. It means the
encoded routes failed on false premises; it is **not** proof of the negated conclusion.
A future specification must separate failed support from independently derived refutation.

## Reproducing checks

From the repository root, with dependencies from requirements.txt installed:

```console
python -m unittest discover -s tests -v
python audit_repro.py
```

The regression suite covers negative queries, input/derived conflicts, final premises,
more than 256 bindings, reordered facts, explicit resource limits, strict intermediate
inference, cycles, failed unification, and evidence integrity. Extraction tests use stub
responses and make no live API calls. The audit script distinguishes current solver
results from previously saved LLM evaluation metrics.

## Limits still requiring work

- The legal rules have not received independent legal validation. In particular, the
  known Section 101 Exception 3 and Section 103(2) formalization issues remain.
- General signed reasoning, multiple competing final rules, and arbitrary first-order
  formulas are not supported by this milestone. The first final-rule dispatch remains
  specialized to the existing pilot rules.
- Strict dependency closure does not invoke the defeasible procedure to prove an
  OFFENCE_FINAL prerequisite. Direct penalty queries can therefore remain undetermined
  even when an offence query could derive the prerequisite.
- Ontology checking at the engine boundary still produces warnings, not strict rejection
  of all malformed or ill-typed inputs. There is no full validated rule compiler.
- The negative-intent guard is conservative and lexical. It can reject mixed or nuanced
  evidence, and does not establish general entailment, actor attribution, or extraction
  accuracy. Other polarity mistakes remain possible. LLM facts are still proposals in
  need of evidence review, even when these guards accept them.
- A halted run returns a diagnostic with conflict sources, not a full preserved partial
  proof. Successful audit traces are not independently checked proof certificates.
- Passing tests is not a soundness or completeness theorem. The separate legacy evaluator
  in bns_fol/semantics/evaluator.py is not a formally verified alternative.

## Subsequent milestones and acceptance evidence

1. **Legal specification:** versioned source-to-rule mapping for every supported provision,
   explicit scope/dependencies, and independent legal review of conditions and exceptions.
2. **Formal semantics:** distinguish support/refutation/unknown/conflict, specify defaults
   and rule priorities, and validate a restricted function-free input language.
3. **Proof certificates:** include versioned rules, substitutions, accepted premises, and
   explicit default assumptions; reject outputs that fail an independent checker.
4. **Machine-checked soundness:** formalize the checker and semantics, prove acceptance
   implies derivability, and connect the theorem to the executed implementation. Document
   the trusted computing base and all axioms. Completeness is a separate theorem.
5. **Independent evaluation:** unseen expert-annotated scenarios, extraction error analysis,
   boundary cases and abstention measurements, followed by controlled scope expansion.
