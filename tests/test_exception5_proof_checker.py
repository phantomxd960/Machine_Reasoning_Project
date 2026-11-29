"""Offline proof replay and adversarial checks; no cvc5 dependency required."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from bns_verifier.exception5_proof_checker import check_exception5_proof

ROOT = Path(__file__).resolve().parents[1] / 'data/output/exception5_pilot'


class TestExceptionProofChecker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = json.loads((ROOT / 'results.json').read_text(encoding='utf-8'))
        cls.record = cls.records['age_unknown']
        cls.proof = (ROOT / cls.record['proof_file']).read_text(encoding='utf-8')

    def check(self, proof):
        return check_exception5_proof(proof, self.record['evidence'], self.record['reference']['state'])

    def test_all_saved_proofs_without_solver(self):
        for name, record in self.records.items():
            with self.subTest(name=name):
                self.assertTrue(check_exception5_proof(
                    (ROOT / record['proof_file']).read_text(encoding='utf-8'),
                    record['evidence'], record['reference']['state']))

    def test_changed_evidence_is_rejected(self):
        evidence = dict(self.record['evidence'], age_above_18='YES')
        self.assertFalse(check_exception5_proof(self.proof, evidence, 'UNKNOWN'))

    def test_legacy_symbol_in_proof_is_rejected(self):
        changed = self.proof.replace(
            'unable_to_understand_due_to_unsoundness_of_mind_or_intoxication',
            'unable_to_understand_due_to_mental_illness_or_intoxication')
        self.assertNotEqual(changed, self.proof)
        self.assertFalse(self.check(changed))

    def test_replay_rejects_mismatched_spec_version(self):
        record = dict(self.record, spec_version='exception5-draft-v1')
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / record['proof_file']).write_text(self.proof, encoding='utf-8')
            results = folder / 'results.json'
            results.write_text(json.dumps({'wrong_version': record}), encoding='utf-8')
            replay = subprocess.run([sys.executable, str(ROOT.parents[2] / 'check_exception5_proofs.py'),
                                     '--results', str(results)], capture_output=True, text=True)
            self.assertEqual(replay.returncode, 1, replay.stderr)
            self.assertIn('wrong_version: FAIL', replay.stdout)

    def test_changed_claim_is_rejected(self):
        for claim in ('YES', 'NO', 'CONFLICT', 'invented'):
            self.assertFalse(check_exception5_proof(self.proof, self.record['evidence'], claim))

    def test_tampered_proof_steps_are_rejected(self):
        mutations = [
            ('(= age_above_18 2)', '(= age_above_18 0)'),  # unauthorized assumption
            ('(or ', '(and '),  # unauthorized change to checklist policy
            ('(= 1 1)', '(= 1 2)'),  # false reflexivity
            (':premises (a0 t3)', ':premises (a1 t3)'),  # invalid congruence
            (':rule rare_rewrite', ':rule hole'),
            ('"evaluate"', '"trusted"'),
            (':premises (t219 t220)', ':premises (t220)'),  # invalid final inference
            ('(cl)', '(cl true)'),  # missing final contradiction
        ]
        for old, new in mutations:
            with self.subTest(mutation=old):
                self.assertIn(old, self.proof)
                self.assertFalse(self.check(self.proof.replace(old, new, 1)))

    def test_truncation_trailing_junk_and_unknown_references_are_rejected(self):
        for changed in [self.proof[:-10], self.proof + ' garbage',
                        self.proof.replace(':premises (a0 t3)', ':premises (missing t3)', 1),
                        '((step t0 (cl) :rule refl))', '', '()']:
            with self.subTest(proof=changed[:30]):
                self.assertFalse(self.check(changed))

    def test_types_and_duplicate_options_fail_closed(self):
        for changed in [self.proof.replace('(= 1 1)', '(= true 1)', 1),
                        self.proof.replace(':rule refl', ':rule refl :rule refl', 1)]:
            self.assertFalse(self.check(changed))


try:
    from cvc5 import Kind
    HAS_CVC5 = True
except ImportError:
    HAS_CVC5 = False


@unittest.skipUnless(HAS_CVC5, 'optional cvc5 dependency is not installed')
class TestMandatoryProofGate(unittest.TestCase):
    def test_checker_rejection_prevents_result(self):
        from bns_verifier.exception5_pilot import verify_exception5
        with patch('bns_verifier.exception5_proof_checker.check_exception5_proof', return_value=False):
            with self.assertRaisesRegex(RuntimeError, 'proof checker rejected'):
                verify_exception5({})


if __name__ == '__main__':
    unittest.main()
