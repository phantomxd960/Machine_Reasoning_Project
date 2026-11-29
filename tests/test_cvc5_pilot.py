"""The SMT backend is optional; reference checks run without its dependency."""
import itertools
import unittest
from copy import deepcopy

from bns_verifier.cvc5_pilot import check_certificate, truth_table_certificate, verify, parse_evidence
from bns_verifier.pilot_proof_checker import check_proof

try:
    from cvc5 import Kind
    HAS_CVC5 = True
except ImportError:
    HAS_CVC5 = False


class TestPilotSpecification(unittest.TestCase):
    def test_false_antecedent_is_not_refutation(self):
        result = truth_table_certificate(['CausesDeath(A, B)', '~IntentionToCauseDeath(A, B)'])
        self.assertEqual(result['verdict'], 'UNDETERMINED')
        self.assertEqual({row[2] for row in result['models']}, {True, False})

    def test_certificate_tampering_is_rejected(self):
        facts = ['CausesDeath(A, B)', 'IntentionToCauseDeath(A, B)']
        original = truth_table_certificate(facts)
        for field, value in [('models', []), ('verdict', 'REFUTED'), ('spec_version', 'other')]:
            changed = deepcopy(original)
            changed[field] = value
            self.assertFalse(check_certificate(facts, changed))

    def test_input_scope_is_explicit(self):
        for fact in ['Murder(A, B)', 'PrimaFacieMurder(A, B)', 'CausesDeath(B, A)',
                     'CausesDeath(A)', '~~CausesDeath(A, B)', 'Person(A)', 5]:
            with self.subTest(fact=fact), self.assertRaises(ValueError):
                parse_evidence([fact])

    def test_spacing_and_actor_renaming(self):
        self.assertEqual(parse_evidence(['¬ CausesDeath( X , Y )'], 'X', 'Y'), [(0, False)])


@unittest.skipUnless(HAS_CVC5, 'optional cvc5 dependency is not installed')
class TestCvc5Pilot(unittest.TestCase):
    def test_all_16_evidence_subsets_match_exhaustive_semantics(self):
        literals = ['CausesDeath(A, B)', '~CausesDeath(A, B)',
                    'IntentionToCauseDeath(A, B)', '~IntentionToCauseDeath(A, B)']
        for mask in itertools.product((False, True), repeat=4):
            facts = [fact for fact, included in zip(literals, mask) if included]
            with self.subTest(facts=facts):
                result = verify(facts)
                self.assertTrue(result.independent_semantic_check_passed)
                self.assertEqual(result.verdict, truth_table_certificate(facts)['verdict'])
                if result.verdict == 'CONFLICTING':
                    self.assertEqual(set(result.checks), {'consistency'})

    def test_supported_has_exported_unsat_proof(self):
        result = verify(['CausesDeath(A, B)', 'IntentionToCauseDeath(A, B)'])
        self.assertEqual(result.verdict, 'SUPPORTED')
        self.assertEqual(result.checks['negated_query'], 'unsat')
        self.assertIn('(step', result.proof_artifacts['negated_query'])
        self.assertIn('(assert (not Q))', result.smt_artifacts['negated_query'])
        self.assertTrue(result.solver_proof_independently_checked)
        proof = result.proof_artifacts['negated_query']
        evidence = [(0, True), (1, True)]
        self.assertTrue(check_proof(proof, evidence, False))
        self.assertFalse(check_proof(proof, [(0, True)], False))
        self.assertFalse(check_proof(proof.replace('(assume a1 D)', '(assume a1 Q)'), evidence, False))
        self.assertFalse(check_proof(proof.replace(':rule resolution', ':rule hole'), evidence, False))
        self.assertFalse(check_proof(proof.replace('(cl)', '(cl Q)'), evidence, False))

    def test_undetermined_has_opposite_witnesses(self):
        result = verify(['CausesDeath(A, B)'])
        self.assertFalse(result.witnesses['negated_query']['Q'])
        self.assertTrue(result.witnesses['positive_query']['Q'])

    def test_order_duplicates_and_renaming(self):
        facts = ['IntentionToCauseDeath(X, Y)', 'CausesDeath(X, Y)']
        for variant in [facts, list(reversed(facts)), facts + facts]:
            self.assertEqual(verify(variant, 'X', 'Y').verdict, 'SUPPORTED')


if __name__ == '__main__':
    unittest.main()
