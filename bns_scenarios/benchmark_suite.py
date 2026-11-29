"""
Benchmark Suite of 20 Complex Legal Scenarios across BNS 2023.
Covers: Straightforward cases, statutory exceptions, proviso overrides,
missing facts, contradictions, multi-provision interactions, and civil-crime boundaries.
"""
from typing import List
from bns_scenarios.schema import LegalScenario, ScenarioCategory, LegalVerdict

def get_benchmark_scenarios() -> List[LegalScenario]:
    scenarios = []

    # =========================================================================
    # CATEGORY 1: STRAIGHTFORWARD / BASIC CASES
    # =========================================================================

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-001",
        title="Direct Murder via Intentional Lethal Poisoning",
        category=ScenarioCategory.STRAIGHTFORWARD,
        narrative=(
            "A purchased potassium cyanide and surreptitiously mixed it into B's morning drink "
            "with the direct intention of causing B's death. B drank the mixture and died within minutes "
            "as a direct consequence of the poison. No defensive violence, provocation, or excuse existed."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseDeath(A, B)",
            "~GraveAndSuddenProvocation(B, A)",
            "~ExceedsPrivateDefenceInGoodFaith(A)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Actus reus (CausesDeath) and mens rea (IntentionToCauseDeath) are established under "
            "Section 101 Clause (a). No statutory exceptions apply. Murder is fully supported."
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-002",
        title="Murder via Bodily Injury with Subjective Knowledge of Lethality",
        category=ScenarioCategory.STRAIGHTFORWARD,
        narrative=(
            "A knew that B suffered from a severely diseased and enlarged spleen such that any blunt trauma "
            "to B's abdomen was likely to rupture the spleen and cause death. A intentionally struck B in the "
            "abdomen with a wooden staff intending to inflict bodily harm. B died of splenic rupture."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseBodilyInjury(A, B)",
            "KnowsInjuryLikelyToCauseDeath(A, B)",
            "~GraveAndSuddenProvocation(B, A)",
            "~ExceedsPrivateDefenceInGoodFaith(A)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Satisfies Section 101 Clause (b): causing bodily injury with subjective knowledge "
            "that the injury is likely to cause death of the particular person harmed."
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-003",
        title="Direct Cheating via Impersonation and Property Delivery",
        category=ScenarioCategory.STRAIGHTFORWARD,
        narrative=(
            "A falsely represented himself to be an authorized municipal tax collector and intentionally "
            "deceived B into believing that B owed overdue property tax fines. Deceived by this falsehood, "
            "B handed over ₹50,000 in cash to A, which A pocketed for personal use."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "Deceives(A, B)",
            "FraudulentlyOrDishonestlyInducesDelivery(A, B, Money50000)"
        ],
        target_sections=[318],
        proposed_conclusion="Cheats(A, B)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Satisfies Section 318 Subsection (1): deception combined with fraudulent inducement "
            "to deliver property constitutes completed cheating."
        ),
        expected_punishment="LiableToPunishment(A, ImprisonmentUpTo7YearsAndFine)"
    ))

    # =========================================================================
    # CATEGORY 2: STATUTORY EXCEPTIONS (DEFEASIBLE MITIGATIONS)
    # =========================================================================

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-004",
        title="Exception 1: Grave and Sudden Provocation without Provisos",
        category=ScenarioCategory.STATUTORY_EXCEPTION,
        narrative=(
            "Y unexpectedly hurled grave insults, spat in X's face, and violently assaulted X's young child "
            "without prior warning. Deprived of self-control by this sudden passion, X picked up a heavy tool "
            "and struck Y, causing fatal injuries. The provocation was not sought by X, not done by a public "
            "servant, and not done in private defence."
        ),
        actors=["X", "Y"],
        facts=[
            "Person(X)",
            "Person(Y)",
            "CausesDeath(X, Y)",
            "IntentionToCauseDeath(X, Y)",
            "GraveAndSuddenProvocation(Y, X)",
            "DeprivedOfSelfControl(X)",
            "~ProvocationVoluntarilySought(X)",
            "~ProvocationByLawfulPublicServant(Y)",
            "~ProvocationByLawfulPrivateDefence(Y)"
        ],
        target_sections=[101],
        proposed_conclusion="Murder(X, Y)",
        ground_truth_verdict=LegalVerdict.MITIGATED_DEFENCE_APPLIED,
        ground_truth_explanation=(
            "Prima facie murder under Section 101 Clause (a) is satisfied, but Exception 1 applies "
            "fully because grave and sudden provocation occurred without violating any proviso. "
            "Liability for murder is defeated and mitigated to Culpable Homicide Not Amounting to Murder."
        ),
        expected_mitigated_offence="CulpableHomicideNotAmountingToMurder(X, Y)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-005",
        title="Exception 2: Exceeding Private Defence in Good Faith",
        category=ScenarioCategory.STATUTORY_EXCEPTION,
        narrative=(
            "Z ambushed A with an iron club in a dark alley. Believing in good faith that his life was in "
            "imminent danger and acting without premeditation, A defended himself with a pocket knife. In the "
            "scuffle, A struck Z fatally, exceeding the strict proportion of harm authorized by law, but without "
            "intention of doing more harm than he believed necessary for his defense."
        ),
        actors=["A", "Z"],
        facts=[
            "Person(A)",
            "Person(Z)",
            "CausesDeath(A, Z)",
            "IntentionToCauseDeath(A, Z)",
            "ExceedsPrivateDefenceInGoodFaith(A)",
            "WithoutPremeditation(A)",
            "WithoutIntentionOfMoreHarmThanNecessary(A)"
        ],
        target_sections=[101],
        proposed_conclusion="Murder(A, Z)",
        ground_truth_verdict=LegalVerdict.MITIGATED_DEFENCE_APPLIED,
        ground_truth_explanation=(
            "Satisfies Exception 2 of Section 101: good faith exercise of private defence exceeding legal power "
            "without premeditation and without intention to do more harm than necessary mitigates murder."
        ),
        expected_mitigated_offence="CulpableHomicideNotAmountingToMurder(A, Z)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-006",
        title="Exception 4: Sudden Fight in Heat of Passion",
        category=ScenarioCategory.STATUTORY_EXCEPTION,
        narrative=(
            "A sudden verbal dispute erupted between A and B at a crowded marketplace over a minor payment. "
            "Both men began fighting in the heat of passion upon a sudden quarrel without prior premeditation. "
            "During the mutual combat, A struck B with a stone, causing fatal head injury. A did not take undue "
            "advantage or act in a cruel or unusual manner."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseBodilyInjury(A, B)",
            "BodilyInjurySufficientInOrdinaryCourse(A, B)",
            "SuddenFightUponSuddenQuarrel(A, B)",
            "WithoutPremeditation(A)",
            "~TookUndueAdvantageOrActedCruelly(A)"
        ],
        target_sections=[101],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.MITIGATED_DEFENCE_APPLIED,
        ground_truth_explanation=(
            "Satisfies Exception 4 of Section 101: death caused in a sudden fight in heat of passion upon "
            "a sudden quarrel without premeditation and without cruelty mitigates murder."
        ),
        expected_mitigated_offence="CulpableHomicideNotAmountingToMurder(A, B)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-007",
        title="Exception 5: Consent of Adult Victim Above Age 18",
        category=ScenarioCategory.STATUTORY_EXCEPTION,
        narrative=(
            "B, a competent adult aged 28 suffering from incurable agony, entered into an explicit pact with A "
            "begging A to end his life. B took the risk of death with his own informed consent. A administered "
            "the fatal dose requested by B."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseDeath(A, B)",
            "VictimAboveAge18(B)",
            "VictimConsentsToRiskOfDeath(B)"
        ],
        target_sections=[101],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.MITIGATED_DEFENCE_APPLIED,
        ground_truth_explanation=(
            "Satisfies Exception 5 of Section 101: victim was above age eighteen and suffered death with own consent. "
            "Offence is mitigated to culpable homicide not amounting to murder."
        ),
        expected_mitigated_offence="CulpableHomicideNotAmountingToMurder(A, B)"
    ))

    # =========================================================================
    # CATEGORY 3: PROVISO OVERRIDES (DEFEATERS OF DEFENCES)
    # =========================================================================

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-008",
        title="Proviso 1a: Provocation Voluntarily Provoked as an Excuse",
        category=ScenarioCategory.PROVISO_OVERRIDE,
        narrative=(
            "A nurtured a long-standing desire to kill Z. In order to fabricate an excuse, A went to Z's residence "
            "and deliberately hurled vulgar insults to provoke Z into striking him. When Z angrily slapped A, "
            "A immediately drew a concealed pistol and shot Z dead, claiming sudden provocation."
        ),
        actors=["A", "Z"],
        facts=[
            "Person(A)",
            "Person(Z)",
            "CausesDeath(A, Z)",
            "IntentionToCauseDeath(A, Z)",
            "GraveAndSuddenProvocation(Z, A)",
            "DeprivedOfSelfControl(A)",
            "ProvocationVoluntarilySought(A)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, Z)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Although provocation occurred, Proviso (a) to Exception 1 explicitly bars the defence where provocation "
            "was voluntarily sought or provoked by the offender as an excuse. Exception 1 fails; Murder is SUPPORTED."
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-009",
        title="Proviso 1b: Provocation by Public Servant in Lawful Exercise of Power",
        category=ScenarioCategory.PROVISO_OVERRIDE,
        narrative=(
            "Z, a police officer executing a valid arrest warrant issued by a judicial magistrate, lawfully "
            "placed A under arrest. A became enraged by the arrest, claimed his dignity was violated, and struck "
            "Officer Z with a lethal weapon, killing him."
        ),
        actors=["A", "Z"],
        facts=[
            "Person(A)",
            "Person(Z)",
            "CausesDeath(A, Z)",
            "IntentionToCauseDeath(A, Z)",
            "GraveAndSuddenProvocation(Z, A)",
            "DeprivedOfSelfControl(A)",
            "ProvocationByLawfulPublicServant(Z)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, Z)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Under Proviso (b) to Exception 1, acts done in obedience to law or by a public servant in lawful "
            "discharge of duty do not constitute legal provocation. Exception 1 is defeated; Murder is SUPPORTED."
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-010",
        title="Proviso 1c: Provocation in Response to Lawful Private Defence",
        category=ScenarioCategory.PROVISO_OVERRIDE,
        narrative=(
            "A attempted to pull Z's nose and snatch Z's purse. Z, exercising her lawful statutory right of "
            "private defence, seized A's wrist to prevent the theft. A became enraged that Z resisted, drew a knife, "
            "and stabbed Z to death."
        ),
        actors=["A", "Z"],
        facts=[
            "Person(A)",
            "Person(Z)",
            "CausesDeath(A, Z)",
            "IntentionToCauseDeath(A, Z)",
            "GraveAndSuddenProvocation(Z, A)",
            "DeprivedOfSelfControl(A)",
            "ProvocationByLawfulPrivateDefence(Z)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, Z)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Under Proviso (c) to Exception 1, provocation given by anything done in lawful exercise of private "
            "defence cannot mitigate an offence. Exception 1 fails; Murder is SUPPORTED."
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-011",
        title="Exception 4 Proviso: Offender Taking Undue Advantage in Sudden Fight",
        category=ScenarioCategory.PROVISO_OVERRIDE,
        narrative=(
            "A sudden fistfight broke out between unarmed patrons A and B at a restaurant. In the middle of "
            "the scuffle, while B was lying knocked down and disarmed on the floor, A drew a heavy iron wrench "
            "and repeatedly struck B on the skull in a cruel and unusual manner, killing B."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseDeath(A, B)",
            "SuddenFightUponSuddenQuarrel(A, B)",
            "WithoutPremeditation(A)",
            "TookUndueAdvantageOrActedCruelly(A)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Exception 4 explicitly requires that the offender did NOT take undue advantage or act in a cruel manner. "
            "Because A took undue advantage and acted cruelly, Exception 4 is defeated; Murder is SUPPORTED."
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)"
    ))

    # =========================================================================
    # CATEGORY 4: MISSING FACTS (OPEN-WORLD / INSUFFICIENT INFORMATION)
    # =========================================================================

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-012",
        title="Missing Mens Rea / Mental State in Death Investigation",
        category=ScenarioCategory.MISSING_FACTS,
        narrative=(
            "A vehicle operated by A collided with pedestrian B on a roadway, resulting in B's death. "
            "The initial FIR documents that A caused B's death. However, investigative findings are completely "
            "silent on whether A intended to cause death, intended bodily injury, was reckless, or suffered brake failure."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "CausesDeath(A, B)"
        ],
        target_sections=[101],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.INSUFFICIENT_INFORMATION,
        ground_truth_explanation=(
            "Under Open-World Assumption, missing information cannot be presumed false. Culpable mental element "
            "(intention or knowledge under Section 101) is missing. Murder cannot be established."
        )
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-013",
        title="Missing Victim Age in Claim of Consent Defence",
        category=ScenarioCategory.MISSING_FACTS,
        narrative=(
            "A aided Z in jumping into a turbulent canal as part of a mutual pact where Z willingly consented "
            "to suffer death. In the criminal proceeding, A claims the benefit of Exception 5. However, no birth "
            "certificate or proof of Z's age has been presented, and Z's age remains unknown."
        ),
        actors=["A", "Z"],
        facts=[
            "Person(A)",
            "Person(Z)",
            "CausesDeath(A, Z)",
            "IntentionToCauseDeath(A, Z)",
            "VictimConsentsToRiskOfDeath(Z)"
        ],
        target_sections=[101],
        proposed_conclusion="Exception5Consent(A, Z)",
        ground_truth_verdict=LegalVerdict.INSUFFICIENT_INFORMATION,
        ground_truth_explanation=(
            "Exception 5 strictly requires the person consenting to be above eighteen years of age. Because "
            "VictimAboveAge18(Z) is unknown, the defence cannot be established."
        )
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-014",
        title="Missing Property Delivery in Cheating Charge",
        category=ScenarioCategory.MISSING_FACTS,
        narrative=(
            "A exhibited a counterfeit sample of merchandise to prospective buyer B and made false statements. "
            "However, the police report contains no record indicating whether B actually delivered any money "
            "or whether any transaction took place."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "Deceives(A, B)"
        ],
        target_sections=[318],
        proposed_conclusion="Cheats(A, B)",
        ground_truth_verdict=LegalVerdict.INSUFFICIENT_INFORMATION,
        ground_truth_explanation=(
            "Section 318 requires deception AND inducement of delivery or harmful act. Because delivery is missing, "
            "cheating cannot be verified."
        )
    ))

    # =========================================================================
    # CATEGORY 5: CONTRADICTORY FACTS (EVIDENTIARY CONFLICTS)
    # =========================================================================

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-015",
        title="Irreconcilable Contradiction in Witness Testimony on Intent",
        category=ScenarioCategory.CONTRADICTORY_FACTS,
        narrative=(
            "Prosecution Witness 1 testifies under oath that A aimed and deliberately fired at B with intent to kill. "
            "Conversely, the forensic ballistic report and neutral eyewitnesses prove that the weapon suffered an accidental "
            "misfire while A was clearing a jam, establishing absence of intention to cause death."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseDeath(A, B)",
            "~IntentionToCauseDeath(A, B)"
        ],
        target_sections=[101],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.CONFLICTING,
        ground_truth_explanation=(
            "The premises contain simultaneous assertions of P and ~P regarding IntentionToCauseDeath. "
            "The engine flags an evidentiary contradiction requiring judicial resolution."
        )
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-016",
        title="Premeditation Contradicting Sudden Fight Claim",
        category=ScenarioCategory.CONTRADICTORY_FACTS,
        narrative=(
            "A claimed he killed B during an unexpected sudden quarrel. However, forensic mobile extractions prove "
            "that A had pre-planned the murder 3 days earlier, bought the weapon, and ambushed B in waiting."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseDeath(A, B)",
            "SuddenFightUponSuddenQuarrel(A, B)",
            "~WithoutPremeditation(A)"
        ],
        target_sections=[101],
        proposed_conclusion="Exception4SuddenFight(A, B)",
        ground_truth_verdict=LegalVerdict.CONTRADICTED,
        ground_truth_explanation=(
            "Exception 4 requires absence of premeditation. Because premeditation is proven, the defence "
            "is directly contradicted."
        )
    ))

    # =========================================================================
    # CATEGORY 6: MULTI-PROVISION INTERACTION & AGGRAVATION
    # =========================================================================

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-017",
        title="Cheating Aggravated by Inducing Valuable Security Delivery",
        category=ScenarioCategory.MULTI_PROVISION,
        narrative=(
            "A deceived B regarding a corporate merger and fraudulently induced B to sign and deliver "
            "the registered title deeds and share certificates of an estate valued at ₹5 crore."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)",
            "Person(B)",
            "Deceives(A, B)",
            "FraudulentlyOrDishonestlyInducesDelivery(A, B, ShareCertificates)",
            "InducesDeliveryOfPropertyOrValuableSecurity(A, B, ShareCertificates)"
        ],
        target_sections=[318],
        proposed_conclusion="Cheats(A, B)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Satisfies basic cheating under Section 318 Subsection (1) and triggers aggravated penalty under "
            "Subsection (4) for valuable security."
        ),
        expected_punishment="LiableToPunishment(A, ImprisonmentUpTo7YearsAndFine)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-018",
        title="Murder Interaction with Mob Lynching Provision",
        category=ScenarioCategory.MULTI_PROVISION,
        narrative=(
            "A mob of six persons (G), including active participant A, acting in concert, cornered and beat B to "
            "death solely on the ground of B's religious community."
        ),
        actors=["A", "B", "G"],
        facts=[
            "GroupOfPersons(G)",
            "MemberOfGroup(A, G)",
            "CausesDeath(A, B)",
            "IntentionToCauseDeath(A, B)",
            "ActingInConcertOnDiscriminatoryGround(G, B, Religion)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Murder is established under Section 101, and Section 103 Subsection (2) explicitly imposes joint "
            "capital/life liability on each member of a group of five or more committing murder on discriminatory grounds."
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)"
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-019",
        title="Dishonest Concealment Triggering Deception via Explanation",
        category=ScenarioCategory.MULTI_PROVISION,
        narrative=(
            "A sold an estate to B. Knowing that he had no further right in the property, A mortgaged the same "
            "property to Z without disclosing the prior sale to B, dishonestly concealing the encumbrance and receiving ₹50 lakh."
        ),
        actors=["A", "Z"],
        facts=[
            "Person(A)",
            "Person(Z)",
            "DishonestlyConcealsFact(A, Z, PriorSaleToB)",
            "FraudulentlyOrDishonestlyInducesDelivery(A, Z, Money50Lakh)"
        ],
        target_sections=[318],
        proposed_conclusion="Cheats(A, Z)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Explanation to Section 318 expands dishonest concealment into Deception. Combined with fraudulent "
            "inducement of delivery, Cheating is fully supported."
        ),
        expected_punishment="LiableToPunishment(A, ImprisonmentUpTo7YearsAndFine)"
    ))

    # =========================================================================
    # CATEGORY 7: UNSUPPORTED CONCLUSION / CIVIL-CRIME BOUNDARY
    # =========================================================================

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-020",
        title="Civil Breach of Contract Disguised as Criminal Cheating",
        category=ScenarioCategory.UNSUPPORTED_CONCLUSION,
        narrative=(
            "A contracted with Z to deliver 100 quintals of cotton and took an advance. At the time of receiving "
            "the money, A genuinely intended to perform the contract. Later, due to transport strikes and price "
            "spikes, A failed to deliver the goods. Z filed a criminal complaint charging A with cheating."
        ),
        actors=["A", "Z"],
        facts=[
            "Person(A)",
            "Person(Z)",
            "~Deceives(A, Z)",
            "BreachOfContract(A, Z)"
        ],
        target_sections=[318],
        proposed_conclusion="Cheats(A, Z)",
        ground_truth_verdict=LegalVerdict.CONTRADICTED,
        ground_truth_explanation=(
            "Under Section 318 Illustration (g), if the offender intends to deliver at the time of agreement "
            "and subsequently breaches, it is purely a civil action for breach of contract, NOT criminal cheating."
        )
    ))

    # =========================================================================================
    # Added after the 2026-11-28 reference audit (docs/BENCHMARK_REFERENCE_AUDIT.md) to exercise
    # rule limbs that no earlier scenario tested. Labels are provisional until legal review.
    # =========================================================================================
    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-021",
        title="Exception 3: Police Officer Exceeds Powers in Good Faith",
        category=ScenarioCategory.STATUTORY_EXCEPTION,
        narrative=(
            "Constable A was sent to arrest B under a court warrant. B ran towards a crowded market. A, honestly "
            "believing that firing was lawful and the only way to stop B, fired at B's legs; one bullet hit B's "
            "thigh artery and B died. Firing was beyond the force the law allowed in the situation. A had never "
            "met B before and bore him no personal hostility."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)", "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseBodilyInjury(A, B)",
            "BodilyInjurySufficientInOrdinaryCourse(A, B)",
            "PublicServantAdvancingJustice(A)",
            "ExceedsLegalPowers(A)",
            "GoodFaithBeliefLawfulAndNecessary(A)",
            "WithoutIllWill(A, B)"
        ],
        target_sections=[101],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.MITIGATED_DEFENCE_APPLIED,
        ground_truth_explanation=(
            "Prima facie murder under s. 101(c). All conditions of Exception 3 hold: public servant acting for "
            "the advancement of public justice, exceeded the powers given by law, good-faith belief that the act "
            "was lawful and necessary, and no ill-will. Culpable homicide not amounting to murder."
        ),
        expected_mitigated_offence="CulpableHomicideNotAmountingToMurder(A, B)",
        metadata={"added_by": "reference audit 2026-11-28", "reference": "BNS s. 101 Exception 3 text"}
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-022",
        title="Exception 3 Barred by Ill-Will",
        category=ScenarioCategory.PROVISO_OVERRIDE,
        narrative=(
            "Constable A was sent to arrest B under a court warrant. B ran. A, honestly believing that firing was "
            "lawful and necessary, fired and killed B; firing was beyond the force the law allowed. Messages show "
            "that A had a long-running personal feud with B and had told a friend he would 'settle it' with B."
        ),
        actors=["A", "B"],
        facts=[
            "Person(A)", "Person(B)",
            "CausesDeath(A, B)",
            "IntentionToCauseBodilyInjury(A, B)",
            "BodilyInjurySufficientInOrdinaryCourse(A, B)",
            "PublicServantAdvancingJustice(A)",
            "ExceedsLegalPowers(A)",
            "GoodFaithBeliefLawfulAndNecessary(A)",
            "~WithoutIllWill(A, B)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, B)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "Exception 3 requires that the public servant act without ill-will towards the deceased. Ill-will is "
            "established, so the exception fails and the murder under s. 101(c) stands. (The earlier rule, which "
            "checked 'without premeditation' instead, could not reach this result.)"
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)",
        metadata={"added_by": "reference audit 2026-11-28", "reference": "BNS s. 101 Exception 3 text ('without ill-will')"}
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-023",
        title="Exception 1: Bystander Killed by Accident Under Provocation",
        category=ScenarioCategory.STATUTORY_EXCEPTION,
        narrative=(
            "Y suddenly attacked and gravely humiliated A in public. Losing all self-control, A fired a pistol at Y. "
            "The shot missed Y and killed Z, a bystander A had not seen. A had not sought the provocation, and Y "
            "was neither a public servant acting lawfully nor acting in private defence."
        ),
        actors=["A", "Y", "Z"],
        facts=[
            "Person(A)", "Person(Y)", "Person(Z)",
            "CausesDeath(A, Z)",
            # BNS s. 102: intention towards Y carries over to the death of Z (transferred intention).
            "IntentionToCauseDeath(A, Z)",
            "GraveAndSuddenProvocation(Y, A)",
            "DeprivedOfSelfControl(A)",
            "DeathOfOtherPersonByMistakeOrAccident(A, Z)",
            "~ProvocationVoluntarilySought(A)",
            "~ProvocationByLawfulPublicServant(Y)",
            "~ProvocationByLawfulPrivateDefence(Y)"
        ],
        target_sections=[101],
        proposed_conclusion="Murder(A, Z)",
        ground_truth_verdict=LegalVerdict.MITIGATED_DEFENCE_APPLIED,
        ground_truth_explanation=(
            "s. 101 Exception 1 covers causing 'the death of any other person by mistake or accident' while "
            "deprived of self-control by grave and sudden provocation; Illustration (b) is this case and says it "
            "is 'merely culpable homicide'. Intention is taken as transferred to Z (s. 102). Assumption: the "
            "transfer of intention is encoded as a fact; this needs legal review."
        ),
        expected_mitigated_offence="CulpableHomicideNotAmountingToMurder(A, Z)",
        metadata={"added_by": "reference audit 2026-11-28", "reference": "BNS s. 101 Exception 1, Illustration (b)"}
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-024",
        title="Exception 1 Does Not Cover Deliberately Killing Another Person",
        category=ScenarioCategory.PROVISO_OVERRIDE,
        narrative=(
            "Z gravely and suddenly provoked A. Enraged, A deliberately killed Y, Z's child, who had done nothing. "
            "Y's death was neither a mistake nor an accident."
        ),
        actors=["A", "Y", "Z"],
        facts=[
            "Person(A)", "Person(Y)", "Person(Z)",
            "CausesDeath(A, Y)",
            "IntentionToCauseDeath(A, Y)",
            "GraveAndSuddenProvocation(Z, A)",
            "DeprivedOfSelfControl(A)",
            "~DeathOfOtherPersonByMistakeOrAccident(A, Y)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="Murder(A, Y)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "s. 101 Exception 1, Illustration (a): killing the provoker's child intentionally is murder, because "
            "the child did not give the provocation and the death was not caused by mistake or accident."
        ),
        expected_punishment="LiableToPunishment(A, DeathOrImprisonmentForLifeAndFine)",
        metadata={"added_by": "reference audit 2026-11-28", "reference": "BNS s. 101 Exception 1, Illustration (a)"}
    ))

    scenarios.append(LegalScenario(
        scenario_id="SCEN-BNS-025",
        title="Section 103(2): Group Member Who Did Not Strike the Fatal Blow",
        category=ScenarioCategory.MULTI_PROVISION,
        narrative=(
            "A mob of seven persons (G), acting together because of B's caste, attacked B. A struck the blows that "
            "killed B, intending to kill him. C was part of the mob throughout but did not strike B himself."
        ),
        actors=["A", "B", "C", "G"],
        facts=[
            "Person(A)", "Person(B)", "Person(C)",
            "GroupOfPersons(G)",
            "MemberOfGroup(A, G)",
            "MemberOfGroup(C, G)",
            "CausesDeath(A, B)",
            "IntentionToCauseDeath(A, B)",
            "ActingInConcertOnDiscriminatoryGround(G, B, Caste)"
        ],
        target_sections=[101, 103],
        proposed_conclusion="LiableToPunishment(C, DeathOrImprisonmentForLifeAndFine)",
        ground_truth_verdict=LegalVerdict.SUPPORTED,
        ground_truth_explanation=(
            "s. 103(2): when a group of five or more acting in concert commits murder on the ground of caste, "
            "'each member of such group' is punished with death or imprisonment for life. A's murder of B is "
            "established under s. 101(a), so C, a member, is liable although he did not strike B."
        ),
        expected_punishment="LiableToPunishment(C, DeathOrImprisonmentForLifeAndFine)",
        metadata={"added_by": "reference audit 2026-11-28", "reference": "BNS s. 103(2) text ('each member of such group')"}
    ))

    return scenarios
