# Benchmark reference audit: rules and verdicts against statute and case law

Audit date: 2026-11-28. Scope: the 24 GOLD rules (BNS Sections 101, 103, 318) and the 20
benchmark scenarios in `bns_scenarios/benchmark_suite.py`.
Status: **desk audit by the project team with an AI assistant. Not a legal opinion; needs
review by a qualified lawyer before publication.** Findings 1, 2, 3 and 5 were fixed on the same
day; see *Fixes applied* below.

## Sources

| ID | Source | Used for |
|---|---|---|
| S1 | NCRB, *BNS text* (government HTML): https://www.ncrb.mha.gov.in/uploads/SankalanPortal/ChaptersBNS.html | Official wording of ss. 101, 103, 318 |
| S2 | Project copy `data/raw/bns_sections.csv` (derived from India Code, https://www.indiacode.nic.in/handle/123456789/20062) | Compared with S1: ss. 101, 103, 318 and 28 match |
| S3 | Bharatiya Sakshya Adhiniyam 2023, s. 108 (India Code PDF https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf) | Burden of proving exceptions |
| C1 | *K.M. Nanavati v. State of Maharashtra*, AIR 1962 SC 605 (https://future.indiankanoon.org/doc/1596139) | Exception 1: test of grave and sudden provocation |
| C2 | *Surinder Kumar v. Union Territory, Chandigarh*, (1989) 2 SCC 217 (https://future.indiankanoon.org/doc/831184; SC copy https://api.sci.gov.in/jonew/judis/8015.pdf) | Exception 4: four ingredients |
| C3 | *Dasrath Paswan v. State of Bihar*, AIR 1958 Pat 190 (https://future.indiankanoon.org/doc/177998/; summarised in Law Commission Report No. 35, https://www.advocatekhoj.com/library/lawreports/capitalpunishment/135.php) | Exception 5: killing at the deceased's request |
| C4 | Supreme Court judgment of 9 Dec 2025 (https://api.sci.gov.in/supremecourt/2024/36075/36075_2024_14_8_66822_Judgement_09-Dec-2025.pdf) | Exception 4 not available where armed accused inflicts repeated blows |
| M1 | IPC to BNS mapping: IPC 299/300/304/304A → BNS 100/101/105/106 (e.g. https://blog.ipleaders.in/culpable-homicide-under-indian-penal-code/); IPC 420 → BNS 318(4) (e.g. https://www.drishtijudiciary.com/to-the-point/bharatiya-nyaya-sanhita-&-indian-penal-code/offence-of-cheating-under-bns) | Using IPC-era case law for BNS |

Secondary sources (M1) are used only for the section mapping. Verify the mapping against
the government comparative table before citing it.

**Why IPC case law applies.** BNS 101 corresponds to IPC 300 and BNS 318(4) to IPC 420 (M1),
and commentators describe the change as one of numbering rather than substance. Judgments
on IPC 300 and 415/420 are therefore the usual authority for interpreting BNS 101 and 318.
This audit did not compare the IPC and BNS wording line by line; do that before relying on
an IPC judgment for a point of detail.

---

## Part A: rules against the statute (S1)

Legend: ✅ matches the text · ⚠️ narrower or broader than the text · ❌ does not match.

### Section 101: Murder

| Rule | Statute (S1) | Rule as encoded | Result |
|---|---|---|---|
| CL-A | act done with the intention of causing death | `CausesDeath ∧ IntentionToCauseDeath` | ✅ |
| CL-B | intention to cause such bodily injury as the offender knows is likely to cause the death **of the person to whom the harm is caused** | `CausesDeath ∧ IntentionToCauseBodilyInjury ∧ KnowsInjuryLikelyToCauseDeath` | ✅ |
| CL-C | intention of causing bodily injury **to any person**; injury sufficient in the ordinary course of nature | same victim y in every premise | ⚠️ intent to injure a *different* person is not covered |
| CL-D | knows the act is so imminently dangerous it must in all probability cause **death, or such bodily injury as is likely to cause death**; without any excuse | `ImminentlyDangerousAct ∧ KnowledgeOfProbabilityOfDeath ∧ WithoutLawfulExcuse` | ⚠️ the "bodily injury likely to cause death" limb is not in the predicate wording |
| (all) | "culpable homicide is murder" (needs s. 100 first) | uses `CausesDeath`, not culpable homicide | ⚠️ s. 100 is not modelled; acceptable because every clause adds intention or knowledge |
| EXC-1 | deprived of power of self-control by grave and sudden provocation; kills **the provoker, or any other person by mistake or accident** | `GraveAndSuddenProvocation(y, x)`: victim must be the provoker | ⚠️ the "other person by mistake or accident" limb (Illustration (b)) is missing |
| EXC-1 provisos | not (a) sought or voluntarily provoked as an excuse; (b) given by anything done **in obedience to the law**, or by a public servant in lawful exercise of powers; (c) given in lawful private defence | three negated PROVISO premises | ⚠️ proviso (b)'s "obedience to the law" limb is folded into a public-servant-only predicate |
| EXC-1 Explanation | whether provocation was grave and sudden enough is a **question of fact** | treated as an input fact | ✅ (correct to leave it to the fact-finder; see C1 for the test) |
| EXC-2 | good-faith private defence of person or property, exceeds lawful power, **without premeditation**, without intention of more harm than necessary | `ExceedsPrivateDefenceInGoodFaith ∧ WithoutPremeditation ∧ WithoutIntentionOfMoreHarmThanNecessary` | ✅ |
| EXC-3 | public servant (or aiding one) acting for advancement of public justice; **exceeds powers given by law**; act he **in good faith believes lawful and necessary**; **without ill-will** | `PublicServantAdvancingJustice ∧ WithoutPremeditation` | ❌ "without premeditation" is **not** in Exception 3; "exceeds powers" and "without ill-will" are missing. (The project roadmap already lists Exception 3 as a known issue.) |
| EXC-4 | without premeditation, sudden fight, heat of passion, upon sudden quarrel, no undue advantage or cruel/unusual manner | `SuddenFightUponSuddenQuarrel ∧ WithoutPremeditation ∧ ¬TookUndueAdvantageOrActedCruelly` | ✅ matches the four ingredients in C2 (fight/passion/quarrel merged in one predicate) |
| EXC-5 | deceased **above eighteen**, suffers death or takes the risk of death **with his own consent** | `VictimAboveAge18 ∧ VictimConsentsToRiskOfDeath` | ⚠️ BNS **s. 28** (consent invalid if given under fear or misconception known to the actor, or by a person unable to understand due to unsoundness of mind or intoxication) is not applied in the main engine. The Exception 5 pilot does apply it. |
| FINAL / MITIGATED | "except in the cases hereinafter excepted" | `PrimaFacie ∧ ¬Excepted → Murder`; `PrimaFacie ∧ Excepted → CHNAM` | ✅ Punishment for CHNAM (s. 105) is not modelled. |
| Raised-defence default | statute silent; **S3 (BSA s. 108)**: burden of proving an exception is on the accused and the court **shall presume the absence** of such circumstances | exception counts FALSE unless its trigger fact is TRUE | ✅ supported by S3 in spirit. But see SCEN-013: BSA 108 would treat an unproven exception as absent, while the engine answers INSUFFICIENT_INFORMATION once the defence is raised. |

### Section 103: Punishment for murder

| Rule | Statute (S1) | Rule as encoded | Result |
|---|---|---|---|
| 103-SS-1 | murder → death or life imprisonment, and fine | ✅ | ✅ |
| 103-SS-2 | **group of five or more** acting in concert **commits murder** on ground of race, caste or community, sex, place of birth, language, personal belief or similar → **each member** punished | requires `Murder(x, y)` by the member himself; group size is only in the predicate description | ⚠️ (1) a member who did not personally cause death is not covered, although the statute punishes *each member* when the group commits murder; (2) "five or more" is not checked. (Roadmap lists 103(2) as a known issue.) |

### Section 318: Cheating

| Rule | Statute (S1) | Rule as encoded | Result |
|---|---|---|---|
| 318-EXPL | dishonest concealment of facts is a deception | `DishonestlyConcealsFact → Deceives` | ✅ |
| 318-SS-1-DELIVERY | by deceiving, fraudulently or dishonestly induces delivery of property **or consent that any person shall retain any property** | delivery only | ⚠️ the "retain property" limb is missing |
| 318-SS-1-HARM | intentionally induces an act or omission he would not otherwise do, causing or likely to cause damage or harm in body, mind, reputation or property | `Deceives ∧ IntentionallyInducesHarmfulActOrOmission` | ✅ |
| 318-SS-2 / SS-3 | up to 3 years / up to 5 years where bound to protect the victim's interest | ✅ | ✅ |
| 318-SS-4 | cheats and thereby **dishonestly** induces delivery of **any property**, or making/altering/destroying a valuable security | requires a separate fact `InducesDeliveryOfPropertyOrValuableSecurity` | ❌ **Mismatch with the delivery route.** Any cheating by *dishonestly* induced delivery of property already satisfies 318(4); the rules make it depend on a second, separately stated fact. See SCEN-003 and SCEN-019. |

---

## Part B: expected verdicts against illustrations and case law

| Scenario | Expected | Reference | Assessment |
|---|---|---|---|
| 001 poisoning | SUPPORTED, 103(1) | s. 101 Illustration (a) | ✅ |
| 002 enlarged spleen | SUPPORTED, 103(1) | s. 101 Illustration (b) (victim's disease known to accused) | ✅ |
| 003 fake tax collector, ₹50,000 | SUPPORTED, **318(2) up to 3 years** | s. 318(4); IPC 420 → BNS 318(4) (M1) | ⚠️ **verdict ✅, punishment likely wrong.** Cash was dishonestly induced to be delivered, so 318(4) (up to 7 years and fine) applies. |
| 004 provocation, no provisos | MITIGATED (Exc 1) | Exc 1 text; C1 (reasonable-man test; provocation must be grave and sudden) | ✅ on the stipulated facts. Whether spitting and assaulting the child is "grave and sudden" is a question of fact (Explanation); the scenario stipulates it. |
| 005 ambush, knife | MITIGATED (Exc 2) | Exc 2 text and its Illustration (horsewhip) | ✅ |
| 006 market quarrel, stone | MITIGATED (Exc 4) | C2: (i) sudden fight, (ii) no premeditation, (iii) heat of passion, (iv) no undue advantage or cruelty | ✅ all four ingredients are stated |
| 007 consent, lethal dose | MITIGATED (Exc 5) | Exc 5 text; C3 (husband killed wife at her request → s. 304 Part I, not murder) | ✅ Note: active euthanasia remains an offence; Exception 5 only reduces murder to culpable homicide (s. 105). |
| 008 provocation sought | SUPPORTED | Exc 1 proviso (a) | ✅ |
| 009 lawful arrest | SUPPORTED | Exc 1 Illustration (c) (lawful arrest by a bailiff → murder) | ✅ direct match |
| 010 private defence by victim | SUPPORTED | Exc 1 Illustration (e) (nose-pulling, private defence → murder) | ✅ direct match |
| 011 wrench on helpless victim | SUPPORTED | Exc 4 "undue advantage or cruel manner"; C2 ingredient (iv); C4 (armed accused, repeated blows → Exc 4 unavailable) | ✅ |
| 012 vehicle death, intent unknown | INSUFFICIENT | s. 101 needs intention or knowledge | ✅ for the murder question. A court would likely consider s. 106 (causing death by negligence), which is outside the modelled sections. |
| 013 consent, age unknown | INSUFFICIENT (question: Exception5Consent) | Exc 5 requires age above 18; S3 | ⚠️ **Label is epistemic, not judicial.** Under BSA 108 the accused must prove the exception and the court presumes its absence, so a court would hold Exception 5 *not established*. Document that INSUFFICIENT_INFORMATION means "not decidable from the stated facts", not a court outcome. |
| 014 false sample, no delivery | INSUFFICIENT | s. 318 Illustration (c) (cheating complete when Z is induced to buy and pay) | ✅ Delivery is missing. A possible attempt offence is outside scope. |
| 015 witness vs forensics | CONFLICTING | none: system label | ⚠️ Not a legal outcome. A court weighs evidence, and reasonable doubt about intent would benefit the accused. Keep the label, but describe it as a system state. |
| 016 premeditated "sudden fight" | CONTRADICTED (question: Exception4SuddenFight) | C2 ingredient (ii) | ✅ |
| 017 share certificates | SUPPORTED, 318(4) | s. 318(4) | ✅ (318(4) also follows from delivery of property, even without the valuable-security limb). Check the s. 2 definition of "valuable security" if you rely on that limb. |
| 018 mob of six, religious community | SUPPORTED, 103(2) | s. 103(2) grounds: "race, caste or **community**, … **personal belief** or any other similar ground" | ✅ "Religion" is not listed by name; it fits "community" or "personal belief or any other similar ground". Note it as an interpretation. |
| 019 double sale of estate, ₹50 lakh | SUPPORTED, **318(2) up to 3 years** | s. 318 Illustration (i) (verdict); s. 318(4) | ⚠️ **verdict ✅ (direct match with Illustration (i)), punishment likely wrong**: mortgage money was dishonestly induced to be delivered, so 318(4) applies. |
| 020 cotton contract breach | CONTRADICTED | s. 318 Illustration (g) (intention to perform at the time → civil breach, not cheating) | ✅ direct match |

---

## Summary of findings

**Errors to fix**
1. **Section 318(4):** the rule requires an extra fact that the statute does not. SCEN-003 and
   SCEN-019 expect up to 3 years (318(2)), but dishonestly induced delivery of property gives
   **318(4), up to 7 years and fine**. Fix: make 318(4) follow from the delivery route when the
   inducement is dishonest, and relabel the two scenarios.
2. **Exception 3:** the rule adds "without premeditation" (not in the text) and omits "exceeds
   powers", "good-faith belief the act was lawful and necessary" and "without ill-will". No
   benchmark scenario tests Exception 3, so no verdict is affected, but the rule is wrong.

**Narrower than the statute** (no current verdict affected; state as limitations)
3. Exception 1: no "death of another person by mistake or accident" limb; proviso (b) omits
   "obedience to the law".
4. Exception 5: the main engine does not apply s. 28 (invalid consent). The Exception 5 pilot does.
5. Section 103(2): covers only members who personally committed murder; group size not checked.
6. Clause (c): intent to injure a different person not covered. Clause (d): injury limb missing.
7. Section 318(1): the "consent to retain property" limb is missing.

**Labels to document, not change**
8. SCEN-013 INSUFFICIENT_INFORMATION and SCEN-015 CONFLICTING are **system states**. They are
   not what a court would decide (BSA 108 presumes absence of an unproven exception; courts
   resolve conflicting evidence).
9. SCEN-004 and SCEN-006 stipulate characterisations ("grave and sudden", "sudden fight") that
   the statute and case law treat as questions of fact.

**Confirmed by direct statutory illustrations:** SCEN-001, 002, 009, 010, 019 (verdict), 020.
**Confirmed by case law:** SCEN-006 and 016 (C2), 007 (C3), 011 (C2, C4), 004 (C1 test).

## Fixes applied (2026-11-28)

| Finding | Change | Files |
|---|---|---|
| 1. s. 318(4) | New rule `RULE-BNS-318-SS-4-DELIVERY`: cheating + induced delivery of property → up to 7 years and fine. SCEN-003 and SCEN-019 relabelled to `ImprisonmentUpTo7YearsAndFine`. Remaining approximation: the shared delivery predicate covers "fraudulently or dishonestly", while 318(4) says "dishonestly". | `bns_fol/rules/pilot_rules.py`, `bns_scenarios/benchmark_suite.py` |
| 2. Exception 3 | Rule now requires `PublicServantAdvancingJustice(x)`, `ExceedsLegalPowers(x)`, `GoodFaithBeliefLawfulAndNecessary(x)`, `WithoutIllWill(x, y)`. "Without premeditation" removed. Three new predicates. | `pilot_rules.py`, `bns_fol/ontology/signatures.py` |
| 3. Exception 1 limb | New rule `RULE-BNS-101-EXC-1-B` for death of another person by mistake or accident while provoked by z, with the same provisos applied to z. New predicate `DeathOfOtherPersonByMistakeOrAccident(x, y)`, which is the rule's trigger. | `pilot_rules.py`, `signatures.py` |
| 5. s. 103(2) | Rule now punishes any member x of the group when a member m committed the murder. The engine decides that prerequisite murder with its full defence procedure (`_establish_prerequisite_offences`). Group size still not checked separately. | `pilot_rules.py`, `bns_verifier/engine.py` |
| Tests | Exception 3 and 103(2) tests rewritten to the statutory conditions; new tests that the old Exception 3 conditions are not enough and that a mitigated killing gives no 103(2) liability. Rule count 24 → 26; scenario count 20 → 25. | `tests/test_engine_generic.py`, `tests/test_scenarios_verification.py`, `tests/test_llm_proof_checker.py` |
| Proof checker | Handles exceptions with more than one rule and extra variables (the provoker z). An exception rule that is not raised need not be cited. Section 103 questions (SCEN-025) are outside its scope. | `bns_verifier/llm_proof_checker.py`, `bns_verifier/proof_experiment.py` |

### New scenarios

| Scenario | Tests | Expected | Old rules gave | Reference |
|---|---|---|---|---|
| SCEN-BNS-021 | Exception 3 applies | MITIGATED | INSUFFICIENT ✗ | s. 101 Exc 3 text |
| SCEN-BNS-022 | Exception 3 barred by ill-will | SUPPORTED, 103(1) | INSUFFICIENT ✗ | s. 101 Exc 3 ("without ill-will") |
| SCEN-BNS-023 | bystander killed by accident under provocation | MITIGATED | SUPPORTED ✗ (murder) | s. 101 Exc 1, Illustration (b); s. 102 for transferred intention (assumption) |
| SCEN-BNS-024 | provoker's child killed deliberately | SUPPORTED, 103(1) | SUPPORTED ✓ | s. 101 Exc 1, Illustration (a) |
| SCEN-BNS-025 | group member who did not strike | SUPPORTED, 103(2) for C | INSUFFICIENT ✗ | s. 103(2) ("each member of such group") |

With the old rules, SCEN-003 and SCEN-019 also received the 3-year punishment.

### Results after the fixes

- Verification benchmark: 25/25 verdicts; expected punishment derived in 13/13 SUPPORTED scenarios.
- Full test suite: 139 tests pass (cvc5 installed, no skips).
- Proof checker self-test: 19/19 reference proofs accepted (Section 101 questions);
  225/225 inserted errors found with the correct label and step.
- Two-level report (Level 1): unchanged. The saved LLM extraction runs cover the original 20
  scenarios and none of their verdicts changed. New live runs are needed for SCEN-021 to 025.

### Still open
- Exception 5 in the main engine still ignores s. 28 (finding 4); clause (c)/(d) limbs (finding 6);
  318(1) "retain" limb (finding 7); 103(2) group size.
- The pre-recorded offline LLM answers in `bns_verifier/llm_comparator.py` exist only for
  SCEN-001 to 020, so an offline run of `run_llm_comparison.py` reports UNKNOWN for the new
  scenarios. Use a live run.

## Legal review

To be completed by a qualified lawyer. Review Part A (rules), Part B (verdicts) and the five new
scenarios. For each row, mark *agree*, *disagree* or *unsure*, with a reason or authority.

| Field | Entry |
|---|---|
| Reviewer name and qualification | |
| Date | |
| Sources the reviewer relied on | |
| Rows disagreed with (and why) | |
| Changes made after review | |
| Reviewer sign-off | |

Until this table is filled in, describe the labels as *checked against statute and case law by
the authors, not yet reviewed by a lawyer*.
