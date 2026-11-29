import copy
import json
from pathlib import Path
import unittest
import tempfile
from unittest.mock import Mock, patch

from run_exception5_demo import validate_proposal, render, capture_live, fault_checks, response_format_for, FIELDS

CASES = json.loads((Path(__file__).resolve().parents[1] / 'data/scenarios/exception5_demo.json').read_text(encoding='utf-8'))


class TestDemoEvidenceGate(unittest.TestCase):
    def test_capitalization_only_is_accepted_without_modifying_quotes(self):
        proposal = copy.deepcopy(CASES[1]['simulated_proposal'])
        proposal['facts']['age_above_18']['quotes'] = ['the deceased was 16 years old.']
        original = copy.deepcopy(proposal)
        _, errors = validate_proposal(proposal, CASES[1]['narrative'])
        self.assertFalse(errors)
        self.assertEqual(proposal, original)

    def test_changed_age_and_inserted_negation_are_rejected(self):
        for quote in ['The deceased was 25 years old.', 'The deceased was not 16 years old.']:
            proposal = copy.deepcopy(CASES[1]['simulated_proposal'])
            proposal['facts']['age_above_18']['quotes'] = [quote]
            _, errors = validate_proposal(proposal, CASES[1]['narrative'])
            self.assertEqual(errors[0]['field'], 'age_above_18')

    def test_resume_keeps_completed_calls_and_uses_larger_budget(self):
        client = Mock()
        response = Mock()
        choice = Mock(finish_reason='stop')
        choice.message.content = json.dumps(CASES[0]['simulated_proposal'])
        choice.message.refusal = None
        response.choices = [choice]
        response.model_dump.return_value = {'id': 'saved-test-response'}
        client.chat.completions.create.side_effect = [response, RuntimeError('interrupted')]
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            with self.assertRaisesRegex(RuntimeError, 'interrupted'):
                capture_live(CASES[:2], 'openai/gpt-oss-20b', folder, client, provider='groq')
            saved = json.loads((folder/'live_responses.json').read_text())
            # Legacy checkpoints did not record their provider-default limit.
            saved['captures'][CASES[0]['id']].pop('max_completion_tokens')
            (folder/'live_responses.json').write_text(json.dumps(saved))
            client.reset_mock()
            client.chat.completions.create.side_effect = None
            client.chat.completions.create.return_value = response
            result = capture_live(CASES[:2], 'openai/gpt-oss-20b', folder, client,
                                  provider='groq', resume=True, max_completion_tokens=16384)
            self.assertEqual(client.chat.completions.create.call_count, 1)
            self.assertEqual(client.chat.completions.create.call_args.kwargs['max_completion_tokens'], 16384)
            self.assertEqual(result['captures'][CASES[0]['id']], saved['captures'][CASES[0]['id']])
            changed = copy.deepcopy(CASES[:2])
            changed[0]['narrative'] += ' changed'
            client.reset_mock()
            with self.assertRaisesRegex(ValueError, 'prompt or response format changed'):
                capture_live(changed, 'openai/gpt-oss-20b', folder, client, provider='groq', resume=True)
            client.chat.completions.create.assert_not_called()

    def test_groq_strict_schema_covers_all_fields(self):
        for model in ['openai/gpt-oss-20b', 'openai/gpt-oss-120b']:
            fmt = response_format_for('groq', model)
            self.assertEqual(fmt['type'], 'json_schema')
            self.assertTrue(fmt['json_schema']['strict'])
            schema = fmt['json_schema']['schema']
            facts = schema['properties']['facts']
            self.assertEqual(set(facts['required']), set(FIELDS))
            for node in [schema, facts, *facts['properties'].values()]:
                self.assertFalse(node['additionalProperties'])
                self.assertEqual(set(node['required']), set(node['properties']))
        self.assertEqual(response_format_for('groq', 'other-model'), {'type': 'json_object'})
        self.assertEqual(response_format_for('openai', 'gpt-4o-mini'), {'type': 'json_object'})

    def test_fabricated_quote_rejected(self):
        case = next(c for c in CASES if c['id'] == 'unsupported_quote')
        _, errors = validate_proposal(case['simulated_proposal'], case['narrative'])
        self.assertEqual(errors[0]['field'], 'age_above_18')

    def test_real_quote_does_not_prove_semantic_support(self):
        case = next(c for c in CASES if c['id'] == 'misread_real_quote')
        evidence, errors = validate_proposal(case['simulated_proposal'], case['narrative'])
        self.assertFalse(errors)
        self.assertNotEqual(evidence['consent_to_death'], case['evidence']['consent_to_death'])

    def test_missing_fields_are_unknown_and_invalid_keys_rejected(self):
        proposal = {'facts': {}, 'assessment': 'UNRESOLVED', 'explanation': 'No facts'}
        evidence, errors = validate_proposal(proposal, '')
        self.assertEqual(set(evidence.values()), {'UNKNOWN'})
        self.assertFalse(errors)
        proposal['facts']['invented'] = {'state': 'YES', 'quotes': ['x']}
        with self.assertRaises(ValueError):
            validate_proposal(proposal, 'x')

    def test_empty_support_and_bad_states(self):
        proposal = copy.deepcopy(CASES[0]['simulated_proposal'])
        proposal['facts']['age_above_18']['quotes'] = []
        self.assertTrue(validate_proposal(proposal, CASES[0]['narrative'])[1])
        proposal['facts']['age_above_18']['state'] = True
        with self.assertRaises(ValueError):
            validate_proposal(proposal, CASES[0]['narrative'])

    def test_report_escapes_imported_content(self):
        report = {'proposal_origin': '<script>bad()</script>', 'spec_version': 'v2',
                  'cases': [], 'fault_checks': {}}
        rendered = render(report)
        self.assertNotIn('<script>', rendered)
        self.assertIn('&lt;script&gt;', rendered)

    def test_live_capture_keeps_raw_response_without_expected_label_leak(self):
        client = Mock()
        response = Mock()
        choice = Mock(finish_reason='stop')
        choice.message.content = json.dumps(CASES[0]['simulated_proposal'])
        choice.message.refusal = None
        response.choices = [choice]
        response.model_dump.return_value = {'id': 'mock-response', 'model': 'mock-model'}
        client.chat.completions.create.return_value = response
        case = copy.deepcopy(CASES[0])
        case['expected'] = 'SECRET_EXPECTED_SENTINEL'
        case['simulated_proposal'] = {'sentinel': 'DO_NOT_SEND'}
        with tempfile.TemporaryDirectory() as directory:
            result = capture_live([case], 'openai/gpt-oss-20b', Path(directory), client, provider='groq')
            self.assertTrue((Path(directory) / 'live_responses.json').exists())
        messages = json.dumps(client.chat.completions.create.call_args.kwargs['messages'])
        self.assertNotIn('SECRET_EXPECTED_SENTINEL', messages)
        self.assertNotIn('DO_NOT_SEND', messages)
        self.assertEqual(result['captures'][case['id']]['response']['id'], 'mock-response')
        sent_format = client.chat.completions.create.call_args.kwargs['response_format']
        self.assertEqual(sent_format['type'], 'json_schema')
        self.assertEqual(result['captures'][case['id']]['response_format'], sent_format)

    def test_live_has_no_offline_fallback(self):
        with patch.dict('os.environ', {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, 'no simulated fallback'):
                capture_live(CASES, 'unused', Path('.'))

    def test_groq_does_not_use_openai_key(self):
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'dummy'}, clear=True):
            with self.assertRaisesRegex(RuntimeError, 'GROQ_API_KEY'):
                capture_live([], 'unused', Path('.'), provider='groq')

    def test_provider_routes_key_and_endpoint_explicitly(self):
        for provider, env, endpoint in [('groq', 'GROQ_API_KEY', 'https://api.groq.com/openai/v1'),
                                         ('openai', 'OPENAI_API_KEY', 'https://api.openai.com/v1')]:
            constructor = Mock()
            sdk = Mock(OpenAI=constructor)
            with self.subTest(provider=provider), patch.dict('os.environ',
                    {env: 'dummy-test-key', 'OPENAI_BASE_URL': 'https://wrong.example'}, clear=True), \
                    patch.dict('sys.modules', {'openai': sdk}):
                result = capture_live([], 'test-model', Path('.'), provider=provider)
                self.assertEqual(constructor.call_args.kwargs['api_key'], 'dummy-test-key')
                self.assertEqual(constructor.call_args.kwargs['base_url'], endpoint)
                self.assertEqual(result['origin'], f'LIVE_{provider.upper()}_API')
                self.assertNotIn('dummy-test-key', json.dumps(result))


try:
    import cvc5
    HAS_CVC5 = True
except ImportError:
    HAS_CVC5 = False


@unittest.skipUnless(HAS_CVC5, 'optional solver unavailable')
class TestDemoFaultInjection(unittest.TestCase):
    def test_real_gates_and_injected_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            checks = fault_checks(CASES[0], Path(directory))
        self.assertTrue(checks['all_passed'])
        self.assertFalse(checks['inconclusive_branch']['result']['solver_proof_independently_checked'])
