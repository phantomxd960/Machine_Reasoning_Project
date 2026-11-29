"""Regression cases found independently of the original benchmark."""
import unittest

from bns_fol.rules.pilot_rules import get_pilot_rules
from bns_fol.semantics.model import ScenarioFactModel
from bns_fol.semantics.truth_values import TruthValue
from bns_scenarios.benchmark_suite import get_benchmark_scenarios
from bns_scenarios.schema import LegalVerdict
from bns_verifier.engine import LegalVerificationEngine

PF = ['CausesDeath(A, B)', 'IntentionToCauseDeath(A, B)']


def scenario(facts, target='Murder(A, B)'):
    return get_benchmark_scenarios()[0].model_copy(update={
        'facts': facts, 'proposed_conclusion': target, 'expected_punishment': None})


class TestSolverCorrectness(unittest.TestCase):
    def test_negative_queries_are_explicitly_out_of_scope(self):
        for prefix in ['~', '¬']:
            for target in ['Murder(A, B)', 'Cheats(A, B)']:
                with self.subTest(prefix=prefix, target=target):
                    trace = LegalVerificationEngine().verify_scenario(scenario(PF, prefix + target))
                    self.assertEqual(trace.computed_verdict, LegalVerdict.OUT_OF_SCOPE)
                    self.assertEqual(trace.applicable_sanctions, [])
                    self.assertIn('Negative queries', trace.final_legal_explanation)

    def test_derived_conflicts_do_not_become_supported(self):
        cases = [
            (PF + ['~Murder(A, B)'], 'Murder(A, B)', 'Murder(A, B)'),
            (PF + ['~PrimaFacieMurder(A, B)'], 'Murder(A, B)', 'PrimaFacieMurder(A, B)'),
            (['DishonestlyConcealsFact(A, B, Mortgage)', '~Deceives(A, B)',
              'FraudulentlyOrDishonestlyInducesDelivery(A, B, Money)'], 'Cheats(A, B)', 'Deceives(A, B)'),
        ]
        for facts, target, atom in cases:
            for ordered in [facts, list(reversed(facts))]:
                with self.subTest(target=target, facts=ordered):
                    trace = LegalVerificationEngine().verify_scenario(scenario(ordered, target))
                    self.assertEqual(trace.computed_verdict, LegalVerdict.CONFLICTING)
                    self.assertIn(atom + ' vs ~' + atom, trace.conflicting_facts)
                    self.assertEqual(trace.applicable_sanctions, [])
                    self.assertIn('Deduced from', trace.final_legal_explanation)

    def test_final_rule_requires_every_premise(self):
        rules = [r.model_copy(update={'premises': r.premises + ['Person(x)']})
                 if r.rule_type == 'OFFENCE_FINAL' else r for r in get_pilot_rules()]
        engine = LegalVerificationEngine(rules)
        for extra, expected in [([], LegalVerdict.INSUFFICIENT_INFORMATION),
                                (['~Person(A)'], LegalVerdict.CONTRADICTED),
                                (['Person(A)'], LegalVerdict.SUPPORTED)]:
            with self.subTest(extra=extra):
                trace = engine.verify_scenario(scenario(PF + extra))
                self.assertEqual(trace.computed_verdict, expected)
                if expected != LegalVerdict.SUPPORTED:
                    self.assertFalse(any(s.deduced_fact == 'Murder(A, B)' for s in trace.reasoning_steps))
                    self.assertEqual(trace.applicable_sanctions, [])

    def test_witness_after_256_bindings_and_fact_order(self):
        facts = ['Deceives(A, B)'] + [
            f'~FraudulentlyOrDishonestlyInducesDelivery(A, B, P{i})' for i in range(256)]
        good = 'FraudulentlyOrDishonestlyInducesDelivery(A, B, Good)'
        for ordered in [facts + [good], [good] + facts, list(reversed(facts + [good]))]:
            trace = LegalVerificationEngine().verify_scenario(scenario(ordered, 'Cheats(A, B)'))
            self.assertEqual(trace.computed_verdict, LegalVerdict.SUPPORTED)

    def test_strict_intermediate_conclusion_is_derived(self):
        trace = LegalVerificationEngine().verify_scenario(scenario(
            ['VictimAboveAge18(B)', 'VictimConsentsToRiskOfDeath(B)'], 'ExceptedFromMurder(A, B)'))
        self.assertEqual(trace.computed_verdict, LegalVerdict.SUPPORTED)
        self.assertIn('RULE-BNS-101-EXC-5', trace.applicable_rules)
        self.assertIn('RULE-BNS-101-EXC-AGG-5', trace.applicable_rules)

    def test_strict_chain_does_not_invent_missing_premises(self):
        trace = LegalVerificationEngine().verify_scenario(scenario(
            ['VictimConsentsToRiskOfDeath(B)'], 'ExceptedFromMurder(A, B)'))
        self.assertEqual(trace.computed_verdict, LegalVerdict.INSUFFICIENT_INFORMATION)

    def test_recursive_strict_rules_terminate_without_inventing_facts(self):
        template = get_pilot_rules()[0]
        rules = [template.model_copy(update={
            'rule_id': name, 'rule_type': 'OFFENCE_ELEMENT', 'variables': ['x'],
            'premises': [premise], 'conclusion': conclusion})
            for name, premise, conclusion in [('R1', 'P(x)', 'Q(x)'), ('R2', 'Q(x)', 'P(x)')]]
        engine = LegalVerificationEngine(rules)
        self.assertEqual(engine.verify_scenario(scenario([], 'Q(A)')).computed_verdict,
                         LegalVerdict.INSUFFICIENT_INFORMATION)
        self.assertEqual(engine.verify_scenario(scenario(['P(A)'], 'Q(A)')).computed_verdict,
                         LegalVerdict.SUPPORTED)

    def test_binding_limit_is_explicit(self):
        facts = ['Deceives(A, B)'] + [
            f'FraudulentlyOrDishonestlyInducesDelivery(A, B, P{i})' for i in range(4)]
        trace = LegalVerificationEngine(binding_limit=2).verify_scenario(scenario(facts, 'Cheats(A, B)'))
        self.assertEqual(trace.computed_verdict.value, 'RESOURCE_LIMIT')
        self.assertEqual(trace.applicable_sanctions, [])

    def test_failed_unification_cannot_use_another_person(self):
        rules = get_pilot_rules()
        rules = [r.model_copy(update={'conclusion': 'PrimaFacieMurder(C, y)'})
                 if r.rule_type == 'OFFENCE_ELEMENT' and r.section_number == 101 else r for r in rules]
        trace = LegalVerificationEngine(rules).verify_scenario(scenario(PF))
        self.assertNotEqual(trace.computed_verdict, LegalVerdict.SUPPORTED)


class TestFactIntegrity(unittest.TestCase):
    def test_conflicting_insert_preserves_original_fact_and_provenance(self):
        model = ScenarioFactModel()
        model.add_fact('P(A)', source='original evidence')
        with self.assertRaises(ValueError):
            model.add_fact('~P(A)', source='opposing evidence')
        self.assertEqual(model.evaluate_literal('P(A)'), TruthValue.TRUE)
        self.assertEqual(model.provenance('P(A)'), 'original evidence')

    def test_unknown_does_not_erase_evidence(self):
        model = ScenarioFactModel()
        model.add_fact('P(A)', source='original evidence')
        model.add_fact('P(A)', value=TruthValue.UNKNOWN)
        self.assertEqual(model.evaluate_literal('P(A)'), TruthValue.TRUE)


if __name__ == '__main__':
    unittest.main()
