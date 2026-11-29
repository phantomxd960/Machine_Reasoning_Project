# Exception 5 pilot specification — draft v2

**Status: legal review pending.** This is an executable checklist experiment for
one identified incident, not a final murder decision or a judicial evidence evaluator.
It is separate from both the existing production engine and the Section 101(a) pilot.

The [2026-11-28 source audit](EXCEPTION5_SOURCE_AUDIT.md) maps every input and
derived rule to its source or modelling assumption. Independent legal review is
deferred for the research scope; it has not been completed.

## Version 2 migration (2026-11-28)

`exception5-draft-v2` replaces the misleading input
`unable_to_understand_due_to_mental_illness_or_intoxication` with
`unable_to_understand_due_to_unsoundness_of_mind_or_intoxication`.
The new name is used in evidence, SMT symbols, proof assumptions and examples.
The assessment truth tables are unchanged. The independent checker identifier is
now `exception5-alethe-subset-v2`.

There is deliberately no automatic alias: old inputs are rejected, including
inputs containing both names. Reassess the underlying evidence against Section
28(b) before supplying the new field; do not simply relabel a clinical diagnosis.
YES means the specified inability and its relevant cause are established for the
consent at issue; NO means that composite condition is established false. Missing
information remains UNKNOWN and conflicting evidence remains CONFLICT.

The previous seven exports are preserved in
`data/output/exception5_pilot_v1_archive/` as historical artifacts. The current
offline replay command accepts only v2 records and does not replay v1 archives.
Current examples remain in `data/output/exception5_pilot/`. This migration does
not resolve the other assumptions identified in the source audit.

## Sources and interpretation boundaries

- BNS Section 101 Exception 5: age above eighteen and the deceased's own consent to
  death or risk of death. [Government BNS publication](https://bprd.mha.gov.in/uploads/pdf/Final_BNS.pdf).
- BNS Section 28(a): consent caused by fear of injury or misconception of fact, with
  the actor's knowledge or reason to believe that causal defect. Section 28(b):
  inability to understand nature and consequences because of unsoundness of mind or
  intoxication. The latter is not simply a diagnosis or the presence of alcohol.
  [NCRB BNS text, Section 28](https://www.ncrb.mha.gov.in/uploads/SankalanPortal/ChaptersBNS.html).
- Section 28(c)'s under-twelve rule is not independently modelled: the above-eighteen
  requirement already blocks that age range when age is established. This is not a
  general Section 28 implementation.
- BSA Section 108 establishes the exception burden/presumption. It is recorded as a
  dependency, not converted into a rule that a missing software field proves guilt.
  [Government-hosted BSA text](https://www.thc.nic.in/Central%20Governmental%20Acts/Bharatiya%20Sakshya%20Adhiniyam%2C%202023.pdf).
- `act_matches_agreement` is an explicit **draft interpretation requiring legal review**.
  It must not be described as a separately verified statutory test.
- Withdrawal/current consent and additional voluntariness doctrines are not silently
  added. Authorities and legal review are needed before extending the rule set.

All inputs concern the same incident and deceased. The caller must assess identity,
scope, causality, and evidentiary status before assigning them. No narrative or LLM
output is automatically promoted to an accepted fact by this pilot.

## Inputs

Every field accepts YES, NO, UNKNOWN, or CONFLICT; omitted fields become UNKNOWN.
Booleans, numeric stand-ins, unrecognized fields, and invented state names are rejected.

| Field | Meaning |
|---|---|
| age_above_18 | Statutory age condition established for the deceased; not a generic adult label |
| victims_own_consent | Agreement is attributable to the deceased, not a substitute person |
| consent_to_death | Agreement covers death in this incident |
| consent_to_risk_of_death | Agreement covers the risk of death in this incident |
| fear_caused_consent | Fear of injury caused the agreement |
| misconception_caused_consent | Misconception of fact caused the agreement |
| accused_knew_or_had_reason_to_believe_causal_defect | Accused knew/had reason to believe the agreement resulted from the relevant fear/misconception; mere awareness of unrelated fear is insufficient |
| unable_to_understand_due_to_unsoundness_of_mind_or_intoxication | Section 28(b)'s causally linked inability to understand nature and consequence due to unsoundness of mind or intoxication; diagnosis or drinking alone is insufficient |
| act_matches_agreement | Incident matches the agreement's scope; draft interpretation |

`prima_facie` is a separate four-state context input. It is not a verdict supplied by
this checklist. `incident_id` identifies the single context, and defaults to a pilot ID.
No general multi-actor or multi-incident reasoning is attempted.

## Condition structure

```text
Scope = ConsentToDeath OR ConsentToRiskOfDeath
CausalDefect = FearCausedConsent OR MisconceptionCausedConsent
KnownDefect = CausalDefect AND AccusedKnewOrHadReasonToBelieveCausalDefect
InvalidConsent = KnownDefect OR InabilityToUnderstandDueToUnsoundnessOfMindOrIntoxication
Section28Clear = NOT InvalidConsent

Checklist = AgeAbove18 AND OwnConsent AND Scope AND Section28Clear AND ActMatchesAgreement
```

The final line defines the **draft checklist result**, not a certified legal
equivalence defining all of Exception 5. NO on an invalidating circumstance is not
NO on a necessary condition: for example, lack of accused knowledge defeats the
Section 28(a) invalidation route rather than automatically defeating the exception.

No inference is made from silence to absence of invalidity. If fear and misconception
are both NO, knowledge may remain UNKNOWN without blocking that invalidation branch.
If fear is YES and knowledge UNKNOWN, that branch remains UNKNOWN.

## Explicit evidence aggregation policy

For AND, precedence is NO, then CONFLICT, then UNKNOWN, then YES. For OR it is YES,
then CONFLICT, then UNKNOWN, then NO. NOT exchanges YES/NO and preserves the other
states. This is a deliberately specified checklist policy, not classical logic or
an assertion that the statute prescribes these exact four-valued operations.

| AND | YES | NO | UNKNOWN | CONFLICT |
|---|---|---|---|---|
| YES | YES | NO | UNKNOWN | CONFLICT |
| NO | NO | NO | NO | NO |
| UNKNOWN | UNKNOWN | NO | UNKNOWN | CONFLICT |
| CONFLICT | CONFLICT | NO | CONFLICT | CONFLICT |

All source conflicts remain in `reference.conflicting_evidence`, even if an
independent NO blocks the checklist or a YES establishes a disjunction. The
software does not choose between conflicting testimony. NO must mean established
false, not merely some negative evidence alongside positive evidence.

## Results and gates

- YES -> ESTABLISHED_UNDER_DRAFT
- NO -> BLOCKED, with blocking necessary conditions
- UNKNOWN -> UNRESOLVED
- CONFLICT -> REVIEW_CONFLICT
- An incomplete SMT check -> INCONCLUSIVE

The context gate separately reports whether a prima facie offence is established,
missing, false, or conflicting. Even an established checklist never produces
Murder, NotMurder, an acquittal, a sentence, or a conclusive mitigated offence.
`final_offence_verdict` is always NOT_ASSESSED and `judicial_burden` always
NOT_ADJUDICATED. Other exceptions and prosecution obligations remain separate.

## cvc5 and validation boundary

Unlike the first pilot's open Boolean facts, this experiment encodes the four
evidence states as integer data. CONFLICT is a value, not simultaneous P and NOT P
assertions that would make the entire classical theory inconsistent. cvc5 computes
the draft assessment, then proves that no different output state satisfies the
same fixed inputs and policy. That proves the encoded classification, not factual
truth, evidentiary weight, legal completeness, or the soundness of the compiler.

A separate procedural implementation checks the result. Tests cover the complete
16-cell necessary-condition matrix, all 16 age/own-consent states against cvc5,
all 256 Section 28 four-field combinations against cvc5, missing facts, conflict
retention, death/risk disjunction, and context separation. This is not exhaustive
over all nine input fields together.

Alethe proofs are exported and checked by `exception5_proof_checker.py` without
calling cvc5. The checker reconstructs the authorized assumptions from the input
evidence, claimed state and its own encoding of the draft policy. It validates
typed equalities, congruence, ground evaluation and propositional consequences,
and requires a final empty clause (contradiction). Resolution-like steps are
checked for semantic entailment, rather than exact syntactic Alethe derivations.
Unsupported syntax or rules are rejected. This is a restricted checker for this
pilot, not a general integer-arithmetic or Alethe checker.

Proof checking is mandatory before a successful solver result is returned;
rejection raises an error. Accepted results set
`solver_proof_independently_checked` to true. Tests reject altered evidence,
claims, policy assumptions and invalid proof steps, and verify that checker
rejection prevents a result. Saved proofs can also be replayed without cvc5.

The checker itself is not formally verified. Input normalization, field names
and state codes are shared with the pilot; the independently written policy
encoding still requires review. Neither passing tests nor accepted proofs
establish the truth of evidence or validate the legal interpretation.

## Run

Install `requirements-cvc5.txt`, then:

```console
python -m unittest discover -s tests -p test_exception5_pilot.py -v
python run_exception5_pilot.py
python -m unittest discover -s tests -p test_exception5_proof_checker.py -v
python check_exception5_proofs.py
```

Outputs: `data/output/exception5_pilot/results.json`, SMT-LIB inputs and Alethe
proofs. Local installation/access notes are in [CVC5_PILOT.md](CVC5_PILOT.md).
