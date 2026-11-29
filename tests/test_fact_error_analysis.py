"""Tests for Level 1 (reading errors) and the two-level report. No live API calls."""
import json
import unittest
from pathlib import Path

from bns_scenarios.benchmark_suite import get_benchmark_scenarios
from bns_verifier.fact_error_analysis import analyse_scenario, classify_fact_errors, summarise
from bns_verifier.proof_experiment import reference_proof, section101_scenarios
import run_proof_check_experiment as proof_runner
import run_two_level_evaluation as two_level

SCENARIOS = {s.scenario_id: s for s in get_benchmark_scenarios()}
ACTORS = ["A", "B", "Z", "G"]


def labels(extracted, gold):
    return sorted(e["error"] for e in classify_fact_errors(extracted, gold, ACTORS))


class Classification(unittest.TestCase):
    def test_hand_written_facts_have_no_errors(self):
        for sc in SCENARIOS.values():
            with self.subTest(sc.scenario_id):
                self.assertEqual(classify_fact_errors(sc.facts, sc.facts, sc.actors), [])

    def test_person_facts_are_ignored(self):
        self.assertEqual(labels(["Person(A)", "CausesDeath(A, B)"], ["CausesDeath(A, B)"]), [])

    def test_each_label(self):
        gold = ["CausesDeath(A, B)", "IntentionToCauseDeath(A, B)"]
        self.assertEqual(labels(["CausesDeath(A, B)", "~IntentionToCauseDeath(A, B)"], gold), ["WRONG_POLARITY"])
        self.assertEqual(labels(["CausesDeath(A, B)"], gold), ["MISSED_FACT"])
        self.assertEqual(labels(gold + ["WithoutLawfulExcuse(A)"], gold), ["FABRICATED_FACT"])
        self.assertEqual(labels(gold + ["Deceives(A, B)"], gold), ["CONCLUSION_AS_FACT"])
        self.assertEqual(labels(gold + ["~IntentionToCauseDeath(A, B)"], gold), ["INVENTED_CONFLICT"])
        self.assertEqual(labels(["CausesDeath(A, B)", "IntentionToCauseDeath(A, B)"],
                                ["CausesDeath(A, B)", "IntentionToCauseDeath(A, B)", "~IntentionToCauseDeath(A, B)"]),
                         ["CONFLICT_COLLAPSED"])
        self.assertEqual(labels(["CausesDeath(B, A)"], ["CausesDeath(A, B)"]), ["WRONG_ARGUMENTS"])
        self.assertEqual(labels(["CausesDeath(A, B)", "IntentionToCauseBodilyInjury(A, B)"], gold),
                         ["WRONG_PREDICATE"])
        self.assertEqual(labels(["ActingInConcertOnDiscriminatoryGround(G, B, ReligiousCommunity)"],
                                ["ActingInConcertOnDiscriminatoryGround(G, B, Religion)"]), ["WRONG_CONSTANT"])


class VerdictImpact(unittest.TestCase):
    def test_fabricated_element_causes_unsafe_conviction(self):
        sc = SCENARIOS["SCEN-BNS-014"]          # the real GPT-4o grounded/loop error
        row = analyse_scenario(sc, sc.facts + ["IntentionallyInducesHarmfulActOrOmission(A, B)"])
        self.assertEqual(row["verdict_from_extracted"], "SUPPORTED")
        self.assertTrue(row["unsafe_supported"])
        (err,) = row["errors"]
        self.assertEqual(err["error"], "FABRICATED_FACT")
        self.assertTrue(err["changes_verdict"] and err["fixes_verdict"])

    def test_harmless_error_does_not_change_verdict(self):
        sc = SCENARIOS["SCEN-BNS-001"]
        row = analyse_scenario(sc, sc.facts + ["WithoutLawfulExcuse(A)"])
        self.assertTrue(row["verdict_correct"])
        self.assertFalse(row["errors"][0]["changes_verdict"])

    def test_cancelling_errors_are_counted(self):
        # An invented sudden fight (raises Exception 4) and invented cruelty (defeats it) cancel out.
        sc = SCENARIOS["SCEN-BNS-001"]
        row = analyse_scenario(sc, sc.facts + ["SuddenFightUponSuddenQuarrel(A, B)", "WithoutPremeditation(A)",
                                               "TookUndueAdvantageOrActedCruelly(A)"])
        self.assertTrue(row["verdict_correct"])
        self.assertEqual(summarise([row])["right_verdict_by_cancelling_errors"], 1)

    def test_saved_real_runs_reproduce_saved_verdicts(self):
        for path in two_level.SAVED_EXTRACTIONS:
            if not path.exists():
                self.skipTest("saved extraction runs not present")
            data = json.loads(path.read_text(encoding="utf-8"))
            for mode, block in data["modes"].items():
                for rec in block["records"]:
                    with self.subTest(path=path.name, mode=mode, scenario=rec["scenario_id"]):
                        row = analyse_scenario(SCENARIOS[rec["scenario_id"]], rec["extracted"])
                        self.assertEqual(row["verdict_from_extracted"], rec["verdict_from_extracted_facts"])


class Report(unittest.TestCase):
    def test_report_without_and_with_level2(self):
        l1 = two_level.level1([p for p in two_level.SAVED_EXTRACTIONS if p.exists()])
        self.assertIn("Not run yet", two_level.report(l1, None, "loop"))
        # Level 2 rendering only; these proofs are reference proofs, not LLM output.
        records = {sc.scenario_id: {"answer": reference_proof(sc.facts, sc.proposed_conclusion)}
                   for sc in section101_scenarios()}
        results = proof_runner.check_all(section101_scenarios(), records)
        proof = {"meta": {"model": "reference", "origin": "TEST"}, "summary": proof_runner.summarize(results),
                 "results": results}
        text = two_level.report(l1, proof, "loop")
        self.assertIn("Both levels side by side", text)
        self.assertIn("SCEN-BNS-015", text)


if __name__ == "__main__":
    unittest.main()
