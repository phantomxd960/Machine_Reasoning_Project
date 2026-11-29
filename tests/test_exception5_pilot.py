"""Draft specification tests; legal review remains pending."""
import itertools
import unittest
from bns_verifier.exception5_pilot import Evidence, FIELDS, all_required, reference_assessment, verify_exception5

try:
    from cvc5 import Kind
    HAS_CVC5 = True
except ImportError:
    HAS_CVC5 = False


def baseline():
    return dict(age_above_18='YES', victims_own_consent='YES', consent_to_death='YES',
                consent_to_risk_of_death='UNKNOWN', fear_caused_consent='NO',
                misconception_caused_consent='NO', accused_knew_or_had_reason_to_believe_causal_defect='UNKNOWN',
                unable_to_understand_due_to_unsoundness_of_mind_or_intoxication='NO', act_matches_agreement='YES')


class TestExceptionSpecification(unittest.TestCase):
    def test_legacy_incapacity_key_is_rejected(self):
        legacy = 'unable_to_understand_due_to_mental_illness_or_intoxication'
        current = 'unable_to_understand_due_to_unsoundness_of_mind_or_intoxication'
        e = baseline()
        e[legacy] = e.pop(current)
        with self.assertRaises(ValueError):
            reference_assessment(e)
        e[current] = 'NO'
        with self.assertRaises(ValueError):
            reference_assessment(e)

    def test_full_necessary_condition_matrix(self):
        states = list(Evidence)
        expected = [
            ['YES', 'NO', 'UNKNOWN', 'CONFLICT'],
            ['NO', 'NO', 'NO', 'NO'],
            ['UNKNOWN', 'NO', 'UNKNOWN', 'CONFLICT'],
            ['CONFLICT', 'NO', 'CONFLICT', 'CONFLICT'],
        ]
        for i, a in enumerate(states):
            for j, b in enumerate(states):
                self.assertEqual(all_required(a, b).name, expected[i][j])

    def test_unknown_is_not_no(self):
        e = baseline()
        del e['age_above_18']
        self.assertEqual(reference_assessment(e)['assessment'], 'UNRESOLVED')
        e['age_above_18'] = 'NO'
        e['victims_own_consent'] = 'UNKNOWN'
        self.assertEqual(reference_assessment(e)['assessment'], 'BLOCKED')

    def test_no_blocks_but_does_not_erase_conflict(self):
        e = baseline()
        e.update(age_above_18='NO', victims_own_consent='CONFLICT')
        result = reference_assessment(e)
        self.assertEqual(result['assessment'], 'BLOCKED')
        self.assertIn('victims_own_consent', result['conflicting_evidence'])
        self.assertIn('age_above_18', result['blocking_conditions'])

    def test_causal_defect_needs_accused_knowledge(self):
        e = baseline()
        e.update(fear_caused_consent='YES', accused_knew_or_had_reason_to_believe_causal_defect='NO')
        self.assertEqual(reference_assessment(e)['assessment'], 'ESTABLISHED_UNDER_DRAFT')
        e['accused_knew_or_had_reason_to_believe_causal_defect'] = 'UNKNOWN'
        self.assertEqual(reference_assessment(e)['assessment'], 'UNRESOLVED')
        e['accused_knew_or_had_reason_to_believe_causal_defect'] = 'YES'
        self.assertEqual(reference_assessment(e)['assessment'], 'BLOCKED')

    def test_incapacity_blocks_without_knowledge(self):
        e = baseline()
        e['unable_to_understand_due_to_unsoundness_of_mind_or_intoxication'] = 'YES'
        self.assertEqual(reference_assessment(e)['assessment'], 'BLOCKED')

    def test_death_or_risk_is_disjunction(self):
        e = baseline()
        e.update(consent_to_death='NO', consent_to_risk_of_death='YES')
        self.assertEqual(reference_assessment(e)['assessment'], 'ESTABLISHED_UNDER_DRAFT')
        e['consent_to_risk_of_death'] = 'NO'
        self.assertEqual(reference_assessment(e)['assessment'], 'BLOCKED')

    def test_no_unsourced_withdrawal_field_or_boolean_coercion(self):
        for bad in [{'consent_withdrawn': 'YES'}, {'age_above_18': True}, {'age_above_18': 0},
                    {'age_above_18': 'adult'}, []]:
            with self.assertRaises(ValueError):
                reference_assessment(bad)


@unittest.skipUnless(HAS_CVC5, 'optional cvc5 dependency is not installed')
class TestExceptionCvc5(unittest.TestCase):
    def test_all_16_age_and_own_consent_states(self):
        for age, own in itertools.product(Evidence.__members__, repeat=2):
            e = baseline()
            e.update(age_above_18=age, victims_own_consent=own)
            with self.subTest(age=age, own=own):
                result = verify_exception5(e, prima_facie='YES')
                self.assertTrue(result['independent_semantic_check_passed'])
                self.assertEqual(result['assessment'], reference_assessment(e)['assessment'])

    def test_all_256_section28_combinations(self):
        fields = ['fear_caused_consent', 'misconception_caused_consent',
                  'accused_knew_or_had_reason_to_believe_causal_defect',
                  'unable_to_understand_due_to_unsoundness_of_mind_or_intoxication']
        for states in itertools.product(Evidence.__members__, repeat=4):
            e = baseline()
            e.update(zip(fields, states))
            with self.subTest(states=states):
                self.assertTrue(verify_exception5(e)['independent_semantic_check_passed'])

    def test_offence_and_burden_are_not_automatically_decided(self):
        for state in Evidence.__members__:
            result = verify_exception5(baseline(), prima_facie=state)
            self.assertEqual(result['final_offence_verdict'], 'NOT_ASSESSED')
            self.assertEqual(result['judicial_burden'], 'NOT_ADJUDICATED')
            self.assertEqual(result['legal_review_status'], 'PENDING')
            self.assertTrue(result['solver_proof_independently_checked'])
            self.assertEqual(result['alternative_state_check'], 'unsat')
            if state != 'YES':
                self.assertNotEqual(result['applicability'], 'CHECKLIST_ASSESSED')

    def test_missing_all_conditions_stays_unresolved(self):
        result = verify_exception5({})
        self.assertEqual(result['assessment'], 'UNRESOLVED')
        self.assertEqual(set(result['reference']['unknown_evidence']), set(FIELDS))


if __name__ == '__main__':
    unittest.main()
