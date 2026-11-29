import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from run_reasoning_experiment import cases, messages_for, trace_for, judge, capture, STEPS
from bns_verifier.exception5_pilot import FIELDS, reference_assessment


class TestReasoningExperiment(unittest.TestCase):
    def test_cases_unique_and_prompts_contain_exact_facts_only(self):
        rows = cases()
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({json.dumps(c['evidence'], sort_keys=True) for c in rows}), 16)
        for case in rows:
            prompt = json.loads(messages_for(case)[1]['content'])
            self.assertEqual(prompt['facts'], case['evidence'])
            self.assertEqual(set(prompt), {'facts', 'question'})
            self.assertEqual(set(prompt['facts']), set(FIELDS))

    def test_trace_matches_reference_all_cases_and_covers_four_states(self):
        states = set()
        for case in cases():
            trace = trace_for(case['evidence'])
            self.assertEqual([r['step'] for r in trace], STEPS)
            self.assertEqual(trace[-1]['result'], reference_assessment(case['evidence'])['state'])
            states.add(trace[-1]['result'])
        self.assertEqual(states, {'YES', 'NO', 'UNKNOWN', 'CONFLICT'})

    def test_intermediate_error_is_visible_even_if_final_answer_matches(self):
        trace = trace_for(cases()[0]['evidence'])
        answer = {'steps': {r['step']: r['result'] for r in trace},
                  'assessment': 'ESTABLISHED_UNDER_DRAFT', 'explanation': 'Test response'}
        self.assertEqual(judge(answer, trace, 'ESTABLISHED_UNDER_DRAFT')['status'], 'AGREE')
        answer['steps']['causal_defect'] = 'YES'
        result = judge(answer, trace, 'ESTABLISHED_UNDER_DRAFT')
        self.assertEqual(result['status'], 'AGREE')
        self.assertEqual(result['step_differences'][0]['step'], 'causal_defect')
        answer['assessment'] = 'BLOCKED'
        self.assertEqual(judge(answer, trace, 'ESTABLISHED_UNDER_DRAFT')['status'], 'DISAGREE')
        self.assertEqual(judge([], trace, 'BLOCKED')['status'], 'INVALID_RESPONSE')

    def test_resume_does_not_repeat_calls_or_accept_changed_facts(self):
        client = Mock()
        response = Mock()
        choice = Mock(finish_reason='stop')
        choice.message.refusal = None
        choice.message.content = '{}'
        response.choices = [choice]
        response.model_dump.return_value = {'id': 'mock'}
        client.chat.completions.create.return_value = response
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            capture(cases()[:1], output, 'groq', 'openai/gpt-oss-20b', client=client)
            client.reset_mock()
            capture(cases()[:1], output, 'groq', 'openai/gpt-oss-20b', resume=True, client=client)
            client.chat.completions.create.assert_not_called()
            changed = copy.deepcopy(cases()[:1])
            changed[0]['evidence']['age_above_18'] = 'NO'
            with self.assertRaisesRegex(ValueError, 'facts, rules or response format'):
                capture(changed, output, 'groq', 'openai/gpt-oss-20b', resume=True, client=client)
