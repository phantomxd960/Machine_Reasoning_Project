"""Tests for the hard test set, the shared LLM client, the unified runner and the demo.
No live API calls: a fake client answers from the hand-written facts."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from bns_scenarios.hard_suite import get_all_scenarios, get_hard_scenarios
from bns_verifier import direct_verdict
from bns_verifier.engine import LegalVerificationEngine
from bns_verifier.llm_client import LLMClient, _retry_after, model_slug
from bns_verifier.proof_experiment import (
    PROMPT_VERSION, PROMPT_VERSION_V2, build_messages, reference_proof, run_mutation_suite,
    section101_scenarios)
import run_all_experiments as runner

SCENARIOS = get_all_scenarios()


def _response(content, finish="stop"):
    message = SimpleNamespace(content=content, refusal=None)
    usage = SimpleNamespace(model_dump=lambda: {"total_tokens": 1})
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish)],
                           model="fake", usage=usage)


class FakeCompletions:
    """Answers correctly from the hand-written facts. Can refuse temperature=0 and rate-limit once."""

    def __init__(self, reject_temperature=False, rate_limit_once=False):
        self.reject_temperature, self.rate_limit_once = reject_temperature, rate_limit_once
        self.calls = 0

    def create(self, **request):
        if self.reject_temperature and "temperature" in request:
            raise Exception("Unsupported value: 'temperature' does not support 0 with this model.")
        if self.rate_limit_once:
            self.rate_limit_once = False
            raise Exception("Error code: 429 - Rate limit reached. Please try again in 0.01s.")
        self.calls += 1
        text = "\n".join(m["content"] for m in request["messages"])
        sc = next((s for s in SCENARIOS if s.narrative in text), None)
        if "PROPOSED CHARGE" in text:
            body = json.dumps({"reasoning": "fake", "verdict": sc.ground_truth_verdict.value.lower().replace("_", " ")})
            # The CoT prompt is answered inside ```json fences, as models without JSON mode often do.
            return _response(f"```json\n{body}\n```" if "think step by step" in text else body)
        if "step-by-step proof" in text:
            facts = [l[2:] for l in text.split("FACTS:\n")[1].split("\n\nQUESTION")[0].split("\n")]
            query = text.split("QUESTION: Does ")[1].split(" hold?")[0]
            return _response(json.dumps(reference_proof(facts, query)))
        if "ATOMS:" in text:
            return _response(json.dumps({"answers": []}))
        return _response(json.dumps({"facts": sc.facts}))


def fake_llm(**kw):
    client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions(**kw)))
    return LLMClient("openai", "fake-model", client=client, verbose=False)


class HardSuiteTests(unittest.TestCase):
    def test_fifteen_hard_scenarios_with_unique_ids_and_traps(self):
        hard = get_hard_scenarios()
        self.assertEqual(len(hard), 15)
        self.assertEqual(len({s.scenario_id for s in SCENARIOS}), 40)
        for s in hard:
            self.assertTrue(s.metadata.get("trap"), s.scenario_id)

    def test_solver_gives_every_expected_verdict_and_punishment(self):
        engine = LegalVerificationEngine()
        for s in SCENARIOS:
            t = engine.verify_scenario(s)
            self.assertTrue(t.verdict_matches_ground_truth, f"{s.scenario_id}: {t.computed_verdict}")
            if s.expected_punishment:
                self.assertTrue(t.sanction_matches_expected, s.scenario_id)

    def test_every_verdict_kind_is_covered_by_the_hard_set(self):
        kinds = {s.ground_truth_verdict.value for s in get_hard_scenarios()}
        self.assertEqual(kinds, {"SUPPORTED", "INSUFFICIENT_INFORMATION", "CONFLICTING",
                                 "CONTRADICTED", "OUT_OF_SCOPE"})

    def test_checker_self_test_on_all_section101_questions(self):
        res = run_mutation_suite(section101_scenarios(SCENARIOS))
        self.assertEqual(res["reference_proofs_accepted"], len(res["reference_proofs"]))
        self.assertEqual(res["detected"], res["mutation_cases"])
        self.assertEqual(res["correct_label_and_step"], res["mutation_cases"])


class LLMClientTests(unittest.TestCase):
    def test_temperature_fallback_is_recorded(self):
        llm = fake_llm(reject_temperature=True)
        sc = SCENARIOS[0]
        parsed, call = llm.chat_json(direct_verdict.build_messages(sc.narrative, sc.proposed_conclusion))
        self.assertIsNotNone(parsed)
        self.assertNotEqual(call["temperature"], 0)
        self.assertIn("provider default", llm.describe()["temperature"])

    def test_rate_limit_is_retried(self):
        llm = fake_llm(rate_limit_once=True)
        sc = SCENARIOS[0]
        with mock.patch("time.sleep"):
            parsed, call = llm.chat_json(direct_verdict.build_messages(sc.narrative, sc.proposed_conclusion))
        self.assertIsNotNone(parsed)
        self.assertEqual(call["temperature"], 0)

    def test_out_of_credit_stops_without_retrying(self):
        from bns_verifier.llm_client import OutOfCredit
        calls = []

        def create(**r):
            calls.append(1)
            raise Exception("Error code: 429 - {'error': {'type': 'insufficient_quota', "
                            "'code': 'credit_balance_exhausted'}}")
        llm = LLMClient("openai", "m", client=SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=create))))
        with mock.patch("time.sleep") as sleep, self.assertRaises(OutOfCredit):
            llm.chat_json([{"role": "user", "content": "x"}])
        sleep.assert_not_called()
        self.assertEqual(len(calls), 1)

    def test_timeout_is_retried(self):
        calls = []

        class APITimeoutError(Exception):
            pass

        def create(**r):
            calls.append(1)
            if len(calls) < 3:
                raise APITimeoutError("Request timed out.")
            return _response('{"verdict": "SUPPORTED"}')
        llm = LLMClient("groq", "m", client=SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=create))), verbose=False)
        with mock.patch("time.sleep"):
            parsed, _ = llm.chat_json([{"role": "user", "content": "x"}])
        self.assertEqual(parsed, {"verdict": "SUPPORTED"})
        self.assertEqual(len(calls), 3)

    def test_cut_off_answer_is_invalid(self):
        comp = SimpleNamespace(create=lambda **r: _response('{"verdict": "SUPP', finish="length"))
        llm = LLMClient("openai", "m", client=SimpleNamespace(chat=SimpleNamespace(completions=comp)))
        parsed, call = llm.chat_json([{"role": "user", "content": "x"}])
        self.assertIsNone(parsed)
        self.assertFalse(call["valid_json"])

    def test_cot_prompt_reasons_first_and_plain_prompt_is_unchanged(self):
        plain = direct_verdict.build_messages("S", "C")[1]["content"]
        cot = direct_verdict.build_messages("S", "C", cot=True)[1]["content"]
        self.assertTrue(plain.endswith("Respond in JSON format with two keys: 'verdict' and 'reasoning'."))
        self.assertIn("step by step", cot)
        self.assertLess(cot.index("'reasoning'"), cot.index("'verdict'"))

    def test_json_parsing_and_parameter_fallbacks(self):
        from bns_verifier.llm_client import PROVIDERS, parse_json
        self.assertEqual(parse_json('```json\n{"a": 1}\n```'), {"a": 1})
        self.assertEqual(parse_json('Here: {"a": 1} done'), {"a": 1})
        self.assertIsNone(parse_json("no json"))
        self.assertTrue({"gemini", "cerebras", "openrouter", "ollama"} <= set(PROVIDERS))
        seen = []

        def create(**r):
            seen.append(sorted(r))
            if "max_completion_tokens" in r:
                raise Exception("Unsupported parameter: 'max_completion_tokens'")
            if "response_format" in r:
                raise Exception("response_format is not supported by this model")
            return _response('{"verdict": "SUPPORTED", "reasoning": "x"}')
        llm = LLMClient("openai", "m", client=SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=create))), verbose=False)
        parsed, call = llm.chat_json([{"role": "user", "content": "x"}])
        self.assertEqual(parsed["verdict"], "SUPPORTED")
        self.assertFalse(call["json_mode"])
        self.assertIn("max_tokens", seen[-1])

    def test_reply_as_plain_text_is_handled(self):
        from bns_verifier.llm_client import UnexpectedReply
        good = json.dumps({"id": "x", "object": "chat.completion", "created": 0, "model": "gpt-4o-mini",
                           "choices": [{"index": 0, "finish_reason": "stop",
                                        "message": {"role": "assistant", "content": '{"verdict": "SUPPORTED"}'}}]})
        llm = LLMClient("github", "openai/gpt-4o-mini", client=SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=lambda **r: good))), verbose=False)
        parsed, call = llm.chat_json([{"role": "user", "content": "x"}])
        self.assertEqual(parsed, {"verdict": "SUPPORTED"})
        self.assertEqual(call["model_reported"], "gpt-4o-mini")
        bad = LLMClient("github", "m", client=SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=lambda **r: "Unauthorized: token lacks models:read"))))
        with self.assertRaises(UnexpectedReply) as ctx:
            bad.chat_json([{"role": "user", "content": "x"}])
        self.assertIn("models:read", str(ctx.exception))

    def test_helpers(self):
        self.assertEqual(model_slug("openai/gpt-oss-120b"), "gpt-oss-120b")
        self.assertAlmostEqual(_retry_after("Please try again in 1m2.5s."), 63.5)
        self.assertEqual(direct_verdict.normalise_verdict("Mitigated defence applied"), "MITIGATED_DEFENCE_APPLIED")
        self.assertEqual(direct_verdict.normalise_verdict("guilty"), "UNPARSEABLE")


class ProofPromptTests(unittest.TestCase):
    def test_v2_adds_negation_note_and_v1_is_unchanged(self):
        sc = section101_scenarios()[0]
        v1 = build_messages(sc)[0]["content"]
        v2 = build_messages(sc, version=PROMPT_VERSION_V2)[0]["content"]
        self.assertEqual(build_messages(sc, version=PROMPT_VERSION)[0]["content"], v1)
        self.assertNotIn("NEGATED PREMISES", v1)
        self.assertTrue(v2.startswith(v1) and "NEGATED PREMISES" in v2)

    def test_facts_override(self):
        sc = section101_scenarios()[0]
        msg = build_messages(sc, facts=["CausesDeath(A, B)"])[1]["content"]
        self.assertIn("CausesDeath(A, B)", msg)
        self.assertNotIn("IntentionToCauseDeath", msg)


class RunnerTests(unittest.TestCase):
    def test_full_run_resume_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "fake-model"
            scenarios = [s for s in SCENARIOS if s.scenario_id in
                         ("SCEN-BNS-001", "SCEN-BNS-003", "HARD-007", "HARD-011")]
            runner.check_settings(out / "run_info.json", {
                "provider": "openai", "model": "fake-model", "max_completion_tokens": 16384,
                "prompt_versions": {}, "scenario_ids": [s.scenario_id for s in scenarios], "started_at": "t"})
            llm = fake_llm()
            runner.run_solver(scenarios, out)
            runner.run_direct(scenarios, out, llm)
            runner.run_direct(scenarios, out, llm, cot=True)
            runner.run_extraction(scenarios, out, llm, ["baseline"])
            runner.run_level1(scenarios, out)
            runner.run_proofs(scenarios, out, llm)
            calls = llm._client.chat.completions.calls
            # Resuming makes no new calls.
            runner.run_direct(scenarios, out, llm)
            runner.run_extraction(scenarios, out, llm, ["baseline"])
            runner.run_proofs(scenarios, out, llm)
            self.assertEqual(llm._client.chat.completions.calls, calls)

            s = runner.model_summary(out)
            self.assertEqual(s["all"]["solver"]["correct"], 4)
            self.assertEqual(s["all"]["direct"]["correct"], 4)
            self.assertEqual(s["all"]["direct_cot"]["correct"], 4)
            self.assertIn("Direct + CoT", runner.model_report(out))
            self.assertEqual(s["all"]["extraction"]["baseline"]["correct"], 4)
            self.assertEqual(s["all"]["proofs"]["n"], 2)          # 001 and HARD-007 are s.101 questions
            self.assertEqual(s["all"]["proofs"]["valid_strict"], 2)
            self.assertEqual(s["hard"]["direct"]["n"], 2)
            report = runner.model_report(out)
            self.assertIn("HARD-011", report)

    def test_new_experiment_can_be_added_to_an_old_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            info = Path(tmp) / "run_info.json"
            base = {"provider": "openai", "model": "m", "max_completion_tokens": 1,
                    "prompt_versions": {"direct": "v2"}, "scenario_ids": [], "started_at": "t"}
            runner.check_settings(info, base)
            runner.check_settings(info, {**base, "prompt_versions": {"direct": "v2", "direct_cot": "c1"}})
            self.assertEqual(json.loads(info.read_text())["prompt_versions"], {"direct": "v2", "direct_cot": "c1"})
            with self.assertRaises(SystemExit):
                runner.check_settings(info, {**base, "prompt_versions": {"direct": "v3"}})

    def test_new_experiment_from_another_host_needs_add_to(self):
        with tempfile.TemporaryDirectory() as tmp:
            info = Path(tmp) / "run_info.json"
            base = {"provider": "openai", "model": "gpt-4o-mini", "max_completion_tokens": 16384,
                    "prompt_versions": {"direct": "v2"}, "scenario_ids": [], "started_at": "t"}
            runner.check_settings(info, base, ["direct"])
            (Path(tmp) / "direct.json").write_text("{}")
            other = {**base, "provider": "github", "model": "openai/gpt-4o-mini", "max_completion_tokens": 4000,
                     "prompt_versions": {"direct_cot": "c1"}}
            with self.assertRaises(SystemExit):                      # without --add-to
                runner.check_settings(info, other, ["direct_cot"])
            runner.check_settings(info, other, ["direct_cot"], add_to=True)
            saved = json.loads(info.read_text())
            self.assertEqual(saved["experiment_settings"]["direct_cot"]["provider"], "github")
            self.assertEqual(saved["model"], "gpt-4o-mini")         # the folder keeps its original model
            with self.assertRaises(SystemExit):                      # an experiment already run elsewhere
                runner.check_settings(info, {**other, "prompt_versions": {}}, ["direct"], add_to=True)
            # The run records the temperature it used; resuming must still be accepted.
            saved = json.loads(info.read_text())
            saved["experiment_settings"]["direct_cot"]["temperature"] = 0
            info.write_text(json.dumps(saved))
            runner.check_settings(info, other, ["direct_cot"], add_to=True)   # resuming it is fine

    def test_resume_with_other_settings_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            info = Path(tmp) / "run_info.json"
            base = {"provider": "openai", "model": "m", "max_completion_tokens": 1, "prompt_versions": {"a": 1},
                    "scenario_ids": [], "started_at": "t"}
            runner.check_settings(info, base, ["direct"])
            with self.assertRaises(SystemExit):
                runner.check_settings(info, {**base, "max_completion_tokens": 2}, ["direct"])

    def test_negation_format_only_proof_is_separated(self):
        sc = next(s for s in SCENARIOS if s.scenario_id == "SCEN-BNS-008")
        proof = reference_proof(sc.facts, sc.proposed_conclusion)
        # Insert a correctly-valued "NOT X" step written without a rule, as o3 did.
        step = next(s for s in proof["steps"] if s["claim"] == "ProvocationVoluntarilySought(A)")
        neg = {"id": "sx", "claim": "NOT ProvocationVoluntarilySought(A)",
               "value": {"TRUE": "FALSE", "FALSE": "TRUE"}.get(step["value"], step["value"]),
               "basis": "RULE", "rules": [], "uses": [step["id"]]}
        proof["steps"].insert(proof["steps"].index(step) + 1, neg)
        from bns_verifier.llm_proof_checker import check_proof
        check = check_proof(sc.facts, sc.proposed_conclusion, proof).to_dict()
        check["status"] = "CHECKED"
        self.assertEqual(runner.proof_class(check, proof), "FORMAT_ONLY")


class DemoTests(unittest.TestCase):
    def test_demo_runs_without_llm(self):
        import demo
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(demo, "SESSIONS", Path(tmp)), \
                mock.patch("sys.argv", ["demo.py", "--no-llm", "--scenario", "HARD-010", "--yes"]):
            buf = io.StringIO()
            with redirect_stdout(buf):
                demo.main()
            text = buf.getvalue()
            self.assertIn("VERDICT: SUPPORTED", text)
            self.assertEqual(len(list(Path(tmp).glob("*.json"))), 1)

    def test_demo_with_fake_llm_on_prepared_scenario(self):
        import demo
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(demo, "SESSIONS", Path(tmp)), \
                mock.patch.object(demo, "LLMClient", lambda p, m, t: fake_llm()), \
                mock.patch("sys.argv", ["demo.py", "--scenario", "HARD-002", "--yes"]):
            buf = io.StringIO()
            with redirect_stdout(buf):
                demo.main()
            text = buf.getvalue()
            self.assertIn("LLM verdict: SUPPORTED", text)
            self.assertIn("LLM proof verdict:", text)
            session = json.loads(next(Path(tmp).glob("*.json")).read_text(encoding="utf-8"))
            # The fake gives no evidence quotes, so every grounded fact is rejected; with --yes the
            # unedited LLM facts are the checked facts, and the solver can only say INSUFFICIENT.
            self.assertEqual(sorted(session["llm_facts"]["accepted"]), ["Person(A)", "Person(Z)"])
            self.assertEqual(session["verdicts"]["Solver on checked facts"], "INSUFFICIENT_INFORMATION")
            self.assertEqual(session["verdicts"]["LLM alone"], "SUPPORTED")


if __name__ == "__main__":
    unittest.main()
