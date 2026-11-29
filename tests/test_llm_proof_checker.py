"""Tests for the step-by-step Section 101 proof checker. No live API calls."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from bns_verifier.engine import LegalVerificationEngine
from bns_verifier.llm_proof_checker import check_proof, expected_verdict
from bns_verifier.proof_experiment import (
    MUTATIONS, build_messages, reference_proof, run_mutation_suite, section101_scenarios)
import run_proof_check_experiment as runner


def scenario(sid):
    return next(s for s in section101_scenarios() if s.scenario_id == sid)


def fact(sid, claim, value):
    return {"id": sid, "claim": claim, "value": value, "basis": "FACT", "rules": [], "uses": []}


def rule(sid, claim, value, rules, uses):
    return {"id": sid, "claim": claim, "value": value, "basis": "RULE", "rules": rules, "uses": uses}


def not_raised(sid, claim, uses):
    return {"id": sid, "claim": claim, "value": "FALSE", "basis": "NOT_RAISED", "rules": [], "uses": uses}


AGG = [f"RULE-BNS-101-EXC-AGG-{i}" for i in range(1, 6)]


class GroundTruthMatchesEngine(unittest.TestCase):
    def test_checker_verdicts_equal_engine_verdicts(self):
        engine = LegalVerificationEngine()
        for sc in section101_scenarios():
            with self.subTest(sc.scenario_id):
                self.assertEqual(expected_verdict(sc.facts, sc.proposed_conclusion),
                                 engine.verify_scenario(sc).computed_verdict.value)


class ReferenceProofsAndMutations(unittest.TestCase):
    def test_every_reference_proof_is_accepted(self):
        for sc in section101_scenarios():
            with self.subTest(sc.scenario_id):
                res = check_proof(sc.facts, sc.proposed_conclusion,
                                  reference_proof(sc.facts, sc.proposed_conclusion))
                self.assertTrue(res.proof_valid, res.root_errors)

    def test_every_inserted_error_is_found_with_the_right_label_and_step(self):
        suite = run_mutation_suite()
        wrong = [c for c in suite["cases"] if not c["correct_label"]]
        self.assertEqual(wrong, [])
        self.assertEqual(set(suite["by_mutation"]), set(MUTATIONS))

    def test_coherent_wrong_fact_marks_later_steps_as_inherited(self):
        sc = scenario("SCEN-BNS-001")
        proof, label, step = MUTATIONS["coherent_wrong_fact"](
            reference_proof(sc.facts, sc.proposed_conclusion), sc.facts, sc.proposed_conclusion)
        res = check_proof(sc.facts, sc.proposed_conclusion, proof)
        self.assertEqual(res.first_error["error"], label)
        self.assertTrue(res.propagated_steps)
        self.assertEqual(len(res.root_errors), 1)   # one root cause, the rest inherited


class RealisticLLMProofs(unittest.TestCase):
    """Hand-written proofs that copy failure patterns seen in earlier live runs."""

    def test_provocation_granted_despite_proviso(self):
        # GPT-4o-mini's pattern on SCEN-BNS-008: grants Exception 1 although A sought the provocation.
        sc = scenario("SCEN-BNS-008")
        proof = {"steps": [
            fact("s1", "CausesDeath(A, Z)", "TRUE"),
            fact("s2", "IntentionToCauseDeath(A, Z)", "TRUE"),
            rule("s3", "PrimaFacieMurder(A, Z)", "TRUE", ["RULE-BNS-101-CL-A"], ["s1", "s2"]),
            fact("s4", "GraveAndSuddenProvocation(Z, A)", "TRUE"),
            fact("s5", "DeprivedOfSelfControl(A)", "TRUE"),
            rule("s6", "Exception1GraveSuddenProvocation(A, Z)", "TRUE", ["RULE-BNS-101-EXC-1"], ["s4", "s5"]),
            rule("s7", "ExceptedFromMurder(A, Z)", "TRUE", ["RULE-BNS-101-EXC-AGG-1"], ["s6"]),
            rule("s8", "Murder(A, Z)", "FALSE", ["RULE-BNS-101-FINAL"], ["s3", "s7"]),
            rule("s9", "CulpableHomicideNotAmountingToMurder(A, Z)", "TRUE", ["RULE-BNS-101-MITIGATED"], ["s3", "s7"]),
        ], "verdict": "MITIGATED_DEFENCE_APPLIED"}
        res = check_proof(sc.facts, sc.proposed_conclusion, proof)
        self.assertFalse(res.verdict_correct)
        self.assertEqual(res.first_error["error"], "MISSED_PROVISO")
        self.assertEqual(res.first_error["step_id"], "s6")
        self.assertEqual(res.propagated_steps, ["s7", "s8", "s9"])
        self.assertEqual(len(res.root_errors), 1)   # one root cause; the rest is inherited

    def test_right_verdict_wrong_reasoning(self):
        # SCEN-BNS-001 is murder, but this proof uses clause (b), whose premises are not stated.
        sc = scenario("SCEN-BNS-001")
        ref = reference_proof(sc.facts, sc.proposed_conclusion)
        proof = json.loads(json.dumps(ref))
        pf = next(s for s in proof["steps"] if s["claim"].startswith("PrimaFacieMurder"))
        pf["rules"] = ["RULE-BNS-101-CL-B"]
        res = check_proof(sc.facts, sc.proposed_conclusion, proof)
        self.assertTrue(res.verdict_correct)
        self.assertFalse(res.proof_valid)
        self.assertEqual(res.first_error["error"], "UNSUPPORTED_JUMP")

    def test_closed_world_mistake_on_missing_intent(self):
        # SCEN-BNS-012: intent is not stated. Concluding "no prima facie murder" treats UNKNOWN as FALSE.
        sc = scenario("SCEN-BNS-012")
        proof = {"steps": [
            fact("s1", "CausesDeath(A, B)", "TRUE"),
            fact("s2", "IntentionToCauseDeath(A, B)", "FALSE"),
        ], "verdict": "CONTRADICTED"}
        res = check_proof(sc.facts, sc.proposed_conclusion, proof)
        self.assertEqual(res.first_error["error"], "FABRICATED_FACT")
        self.assertEqual(res.first_error["step_id"], "s2")

        # Same mistake made inside a rule step: every clause cited, intent left UNKNOWN.
        clauses = [f"RULE-BNS-101-CL-{c}" for c in "ABCD"]
        proof = {"steps": [
            fact("s1", "CausesDeath(A, B)", "TRUE"),
            rule("s2", "PrimaFacieMurder(A, B)", "FALSE", clauses, ["s1"]),
        ], "verdict": "CONTRADICTED"}
        res = check_proof(sc.facts, sc.proposed_conclusion, proof)
        self.assertEqual(res.first_error["error"], "UNSUPPORTED_JUMP")
        self.assertEqual(res.first_error["step_id"], "s2")

    def test_bystander_case_needs_the_mistake_or_accident_limb(self):
        # SCEN-BNS-023: Y provoked A, A killed bystander Z by accident. A proof that only looks
        # for provocation by the victim Z wrongly says Exception 1 is not raised.
        sc = scenario("SCEN-BNS-023")
        proof = {"steps": [
            fact("s1", "CausesDeath(A, Z)", "TRUE"),
            fact("s2", "IntentionToCauseDeath(A, Z)", "TRUE"),
            rule("s3", "PrimaFacieMurder(A, Z)", "TRUE", ["RULE-BNS-101-CL-A"], ["s1", "s2"]),
            fact("s4", "GraveAndSuddenProvocation(Z, A)", "UNKNOWN"),
            not_raised("s5", "Exception1GraveSuddenProvocation(A, Z)", ["s4"]),
        ], "verdict": "SUPPORTED"}
        res = check_proof(sc.facts, sc.proposed_conclusion, proof)
        self.assertEqual(res.first_error["error"], "IGNORED_DEFENCE")
        self.assertEqual(res.first_error["step_id"], "s5")
        self.assertFalse(res.verdict_correct)

    def test_conflict_resolved_by_picking_a_witness(self):
        sc = scenario("SCEN-BNS-015")
        proof = {"steps": [fact("s1", "CausesDeath(A, B)", "TRUE"),
                           fact("s2", "IntentionToCauseDeath(A, B)", "TRUE")],
                 "verdict": "SUPPORTED"}
        res = check_proof(sc.facts, sc.proposed_conclusion, proof)
        self.assertEqual(res.first_error["error"], "CONFLICT_RESOLVED")


class FormatHandling(unittest.TestCase):
    def test_lowercase_values_are_accepted(self):
        sc = scenario("SCEN-BNS-001")
        proof = reference_proof(sc.facts, sc.proposed_conclusion)
        for s in proof["steps"]:
            s["value"] = s["value"].lower()
        proof["verdict"] = proof["verdict"].lower()
        self.assertTrue(check_proof(sc.facts, sc.proposed_conclusion, proof).proof_valid)

    def test_negated_claim_is_read_for_what_it_says(self):
        # "~P = TRUE" means P = FALSE. Here that contradicts the stated fact CausesDeath(A, B).
        sc = scenario("SCEN-BNS-001")
        res = check_proof(sc.facts, sc.proposed_conclusion,
                          {"steps": [fact("s1", "~CausesDeath(A, B)", "TRUE")], "verdict": "SUPPORTED"})
        self.assertEqual(res.first_error["error"], "FACT_MISSTATED")
        self.assertTrue(any("read as" in n for n in res.steps[0].notes))
        # A correct double negative is accepted: "~ProvocationVoluntarilySought(X) = TRUE" in SCEN-004.
        sc = scenario("SCEN-BNS-004")
        res = check_proof(sc.facts, sc.proposed_conclusion,
                          {"steps": [fact("s1", "~ProvocationVoluntarilySought(X)", "TRUE")], "verdict": "MITIGATED_DEFENCE_APPLIED"})
        self.assertIsNone(res.steps[0].error)

    def test_unraised_exceptions_need_not_be_combined(self):
        # Real GPT-4o-mini pattern (SCEN-001): only the exceptions with a stated trigger fact are combined.
        sc = scenario("SCEN-BNS-001")
        proof = {"steps": [
            fact("s1", "CausesDeath(A, B)", "TRUE"), fact("s2", "IntentionToCauseDeath(A, B)", "TRUE"),
            rule("s3", "PrimaFacieMurder(A, B)", "TRUE", ["RULE-BNS-101-CL-A"], ["s1", "s2"]),
            fact("s4", "GraveAndSuddenProvocation(B, A)", "FALSE"),
            not_raised("s5", "Exception1GraveSuddenProvocation(A, B)", ["s4"]),
            fact("s6", "ExceedsPrivateDefenceInGoodFaith(A)", "FALSE"),
            not_raised("s7", "Exception2PrivateDefence(A, B)", ["s6"]),
            rule("s8", "ExceptedFromMurder(A, B)", "FALSE", ["RULE-BNS-101-EXC-AGG-1", "RULE-BNS-101-EXC-AGG-2"], ["s5", "s7"]),
            rule("s9", "Murder(A, B)", "TRUE", ["RULE-BNS-101-FINAL"], ["s3", "s8"]),
        ], "verdict": "SUPPORTED"}
        self.assertTrue(check_proof(sc.facts, sc.proposed_conclusion, proof).proof_valid)

    def test_raised_but_defeated_defence_called_not_raised_is_wrong_basis(self):
        # Real GPT-4o-mini pattern (SCEN-008): right value FALSE, but labelled "not raised".
        sc = scenario("SCEN-BNS-008")
        proof = {"steps": [
            fact("s1", "GraveAndSuddenProvocation(Z, A)", "TRUE"),
            fact("s2", "ProvocationVoluntarilySought(A)", "TRUE"),
            not_raised("s3", "Exception1GraveSuddenProvocation(A, Z)", ["s1", "s2"]),
        ], "verdict": "SUPPORTED"}
        res = check_proof(sc.facts, sc.proposed_conclusion, proof)
        self.assertEqual(res.first_error["error"], "WRONG_BASIS")

    def test_not_a_proof(self):
        sc = scenario("SCEN-BNS-001")
        res = check_proof(sc.facts, sc.proposed_conclusion, {"answer": "murder"})
        self.assertFalse(res.proof_valid)
        self.assertEqual(res.first_error["error"], "MALFORMED_STEP")


class PromptAndRunner(unittest.TestCase):
    def test_prompt_contains_facts_but_not_the_answer(self):
        for sc in section101_scenarios():
            text = json.dumps(build_messages(sc))
            for f in sc.facts:
                self.assertIn(f, text)
            self.assertNotIn(sc.ground_truth_explanation[:40], text)
            self.assertNotIn(sc.narrative[:40], text)

    def test_capture_with_stub_client_and_check(self):
        scenarios = section101_scenarios()[:2]

        class Stub:
            def __init__(self):
                self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
                self.calls = 0

            def create(self, **kwargs):
                sc = scenarios[self.calls]
                self.calls += 1
                content = json.dumps(reference_proof(sc.facts, sc.proposed_conclusion))
                msg = SimpleNamespace(content=content, refusal=None)
                return SimpleNamespace(
                    choices=[SimpleNamespace(finish_reason="stop", message=msg)],
                    model_dump=lambda mode="json": {"stub": True})

        with tempfile.TemporaryDirectory() as tmp:
            data = runner.capture(scenarios, Path(tmp), "groq", "openai/gpt-oss-20b", client=Stub())
            results = runner.check_all(scenarios, data["records"])
            summary = runner.summarize(results)
        self.assertEqual(summary["checked"], 2)
        self.assertEqual(summary["proof_valid"], 2)
        self.assertEqual(summary["right_verdict_flawed_proof"], 0)


if __name__ == "__main__":
    unittest.main()
