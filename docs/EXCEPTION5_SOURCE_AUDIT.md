# Exception 5: rule-to-source audit

Audit date: 2026-11-28. Scope: `exception5-draft-v1` only.
Status: source comparison completed; independent legal review deferred.
No case-law validation or certification of legal completeness is claimed.

**Implementation follow-up (2026-11-28):** the [v2 specification](EXCEPTION5_SPECIFICATION.md)
has now completed actions 1–2 below. The new runtime field is
`unable_to_understand_due_to_unsoundness_of_mind_or_intoxication`; old keys are
rejected, proofs use the new symbol, and v1 exports are archived separately.
The audit table and action descriptions below preserve the v1 findings for
traceability. The remaining legal and evidence-modelling questions are still open.

## How to read this document

**Text-supported** means the concept is present in the cited statute. It does not
mean that our fact assessment, four-state encoding or interpretation is legally
approved. **Draft assumption** means our modelling choice needs further authority.
**Software policy** describes program behaviour, not a court's evidentiary rule.

## Source register

Sources were accessed on the audit date. These are the editions inspected, not a
certification that every amendment or applicable transitional provision has been
checked through that date. The pilot has no incident-date or jurisdiction selector.

| ID | Source and locator | Access/version notes |
|---|---|---|
| S1 | [Government-hosted BNS PDF](https://cdnbbsr.s3waas.gov.in/s3ec04322f62469c5e3c7dc3e58f5a4d1e/uploads/2024/06/2024062999-1.pdf), Section 101 Exception 5, printed/PDF page 44 | 108-page copy; Section 28 also appears on pages 24–25. A consolidated as-of date was not established in this audit. |
| S2 | [NCRB BNS text](https://www.ncrb.mha.gov.in/uploads/SankalanPortal/ChaptersBNS.html), Section 28(a)–(c) | Government HTML; locate by section number. Cross-checked wording against S1. |
| S3 | [India Code BSA PDF](https://www.indiacode.nic.in/indiacode/bitstream/123456789/20063/1/aa202347.pdf), Section 108, printed/PDF page 39 | Cover states as on 6 October 2025. |

The earlier India Code BNS link in the specification returned an error during
this audit. S1 and S2 provide readable alternatives. No local archival copy or
content hash was created; links alone do not freeze a source version.

## All nine input fields

| Program field | Source basis | Audit result and implementation boundary |
|---|---|---|
| `age_above_18` | S1: “above the age of eighteen years” | Text-supported. The program accepts an assessed state; it does not calculate age from dates. Do not populate it merely from an adult label or a rounded age. |
| `victims_own_consent` | S1: “with his own consent” | Text-supported. Attribution to the correct deceased is a caller obligation, not checked by the solver. |
| `consent_to_death` | S1: “suffers death” in the consent clause | Text-supported scope concept. Assessment of consent is supplied, not inferred from a narrative. |
| `consent_to_risk_of_death` | S1: “takes the risk of death” in that clause | Text-supported alternative. The program combines this with the preceding field using OR. |
| `fear_caused_consent` | S2, 28(a): causative fear of injury | Text-supported; unrelated fear is insufficient for this field. |
| `misconception_caused_consent` | S2, 28(a): causative factual misconception | Text-supported; a general disagreement is not this predicate. |
| `accused_knew_or_had_reason_to_believe_causal_defect` | S2, 28(a): actor's knowledge or reason to believe the causal connection | Text-supported, but compressed into one field. Must concern the same defect and consent, not an unrelated circumstance. |
| `unable_to_understand_due_to_mental_illness_or_intoxication` | S2, 28(b): inability to understand nature and consequence attributable to “unsoundness of mind” or intoxication | **Terminology correction required.** The legacy identifier says mental illness; this is not an interchangeable legal term. A diagnosis or drinking alone must not set this field to YES. |
| `act_matches_agreement` | Motivated by S1's consent scope; no separately formulated test established here | **Draft assumption.** It is an extra necessary input in v1 and can independently block an answer. Do not present it as a verified statutory condition. |

## Derived rules and omissions

| Component | Classification | Audit finding |
|---|---|---|
| Death consent OR risk consent | Text-supported structure, S1 | Four-state OR is still our software policy. |
| (Fear OR misconception) AND relevant knowledge | Text-supported structure, S2, 28(a) | The common knowledge field loses detail. Caller must ensure the causal relationship; mixed/uncertain causes need further modelling. |
| Add incapacity as a separate invalidation branch | Text-supported structure, S2, 28(b) | No actor-knowledge requirement is added to this branch. |
| `section28_clear = NOT invalidity` | Scoped modelling choice | Only the implemented branches are checked. This label must not be read as a comprehensive finding of legally valid consent. |
| Section 28(c) | S2: contextual qualification to the under-twelve restriction | Omitted as a separate input. Our engineering rationale is that the age gate already blocks that range when correctly populated. This does not implement Section 28 generally. |
| Final conjunction of five conditions | Draft checklist | Includes `act_matches_agreement`; not established as a complete legal equivalence. |
| NO/CONFLICT/UNKNOWN precedence; missing input becomes UNKNOWN | Software policy | No statutory source asserts this truth table. Source conflicts remain listed even when another condition blocks the checklist. |
| `prima_facie` and incident identity | Context boundary | Supplied externally. Death, causation and the underlying offence are not proved by this module. |
| Exception burden | S3, Section 108 | Accused bears the exception burden; the court presumes absence of the circumstances. The pilot leaves judicial burden unassessed. Missing database entries are not judicial findings. |
| Final offence, sentence, other exceptions | Outside scope | No verdict follows automatically from checklist failure or success. |
| Withdrawal, timing and additional voluntariness doctrine | Unresolved | No judgment supporting an operational rule was verified in this audit. Neither inclusion nor exclusion is legally validated. |

## Actions resulting from this audit

1. **Correct the explanatory terminology now.** The specification now uses the
   statutory term for Section 28(b) and flags the legacy input name. Runtime keys,
   proof assumptions and saved proofs remain v1; they have not been migrated.
2. **Next schema revision:** replace the misleading incapacity field name with a
   Section-28(b)-specific name, define its evidence contract, and update the solver,
   independent checker, examples and tests together. Version the change explicitly.
3. **Resolve the extra scope condition:** research whether `act_matches_agreement`
   needs a distinct predicate or duplicates the two scope fields. Until then,
   retain the draft label; do not silently drop it or claim completeness.
4. **Attach evidence provenance:** each assigned state should record the source
   passage, relevant person/incident, assessor and uncertainty. The present API
   accepts states without enforcing these records.
5. **Keep legal research separate from test success:** judgment research and
   incident-date applicability remain open tasks. External review is deferred at
   the user's request, not completed by this document.

## Existing test coverage and remaining checks

`tests/test_exception5_pilot.py` checks the age/consent state matrix, 256 combinations
of the four invalidation inputs, scope disjunction, missing inputs, conflicts and
separation from offence/burden decisions. `tests/test_exception5_proof_checker.py`
checks proof integrity. These are tests of the draft policy, not independently
labelled legal cases.

No test currently establishes the legal interpretation of a birthday boundary,
the sufficiency of particular testimony, the meaning of the legacy incapacity
term, or a withdrawal scenario. Before accepting narrative inputs, add examples
that distinguish a diagnosis from functional inability, unrelated fear from a
causal defect, and knowledge about one circumstance from knowledge about another.
Expected legal labels must remain provisional until supported by authority.

## Repeating the audit

For each future change: identify the source and locator; classify it as text,
interpretation or software policy; document uncertainty; update the specification;
then update implementation and tests if behaviour changes. Never use an accepted
solver proof as evidence that the legal source was interpreted correctly.
