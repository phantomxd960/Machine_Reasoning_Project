import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bns_verifier.consent_evidence_guard import consent_review_flags
from run_exception5_demo import compare, FIELDS


class TestConsentEvidenceGuard(unittest.TestCase):
    def test_opposed_accounts_are_source_located(self):
        text = 'A prior fact. One witness says the deceased agreed; another denies that the deceased agreed.'
        flags = consent_review_flags(text)
        self.assertEqual(len(flags), 1)
        flag = flags[0]
        self.assertEqual(flag['action'], 'REVIEW_REQUIRED')
        start, end = flag['source_span']
        self.assertEqual(text[start:end], flag['source_text'])
        self.assertIn('denies', flag['opposing_account'])

    def test_wording_variants(self):
        for text in [
            'A witness reports that the victim consented, but a second witness states the victim did not consent.',
            'The first witness testifies the deceased agreed. The second witness says the deceased never agreed.',
            'ONE WITNESS SAYS THE DECEASED AGREED; ANOTHER DENIES THE DECEASED AGREED.',
        ]:
            with self.subTest(text=text):
                self.assertTrue(consent_review_flags(text))

    def test_no_inference_from_unrelated_or_hypothetical_text(self):
        for text in [
            'One witness says the deceased agreed.',
            'One witness says the deceased agreed; another says the deceased agreed.',
            'One witness says the deceased agreed; another denies that the accused agreed.',
            'If one witness says the deceased agreed; another denies that the deceased agreed.',
            'No one witness says the deceased agreed; another denies that the deceased agreed.',
        ]:
            with self.subTest(text=text):
                self.assertFalse(consent_review_flags(text))

    def test_gate_does_not_depend_on_reference_labels_or_modify_proposal(self):
        narrative = 'One witness says the deceased agreed; another denies that the deceased agreed.'
        proposal = {'facts': {'victims_own_consent': {'state': 'YES', 'quotes': ['the deceased agreed']}},
                    'assessment': 'ESTABLISHED_UNDER_DRAFT', 'explanation': 'Overlooked opposing evidence'}
        original = copy.deepcopy(proposal)
        case = {'id': 'unseen_case', 'narrative': narrative,
                'evidence': {f: 'UNKNOWN' for f in FIELDS}, 'quotes': {},
                'prima_facie': 'YES', 'expected': 'UNRESOLVED'}
        with tempfile.TemporaryDirectory() as directory, patch('run_exception5_demo.save_solver',
                return_value={'assessment': 'UNRESOLVED'}):
            row = compare(case, proposal, Path(directory))
            case['evidence']['victims_own_consent'] = 'YES'
            other = compare(case, proposal, Path(directory))
        self.assertEqual(row['proposal_status'], 'REVIEW_REQUIRED')
        self.assertFalse(row['proposal_accepted_for_automated_use'])
        self.assertEqual(row['evidence_review_flags'], other['evidence_review_flags'])
        self.assertIn('DIAGNOSTIC_ONLY', row['solver_on_proposed_facts_purpose'])
        self.assertEqual(proposal, original)
