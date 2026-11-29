"""Compare LLM and cvc5 on identical structured inputs; no narrative extraction."""
import argparse
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path

from bns_verifier.exception5_pilot import (
    FIELDS, SPEC_VERSION, Evidence, ASSESSMENTS, normalize, all_required, either, opposite)
from run_exception5_demo import PROVIDERS, save_solver

EXPERIMENT = 'identical-facts-v1'
STEPS = ['scope', 'causal_defect', 'known_defect', 'invalidity', 'clear', 'checklist']
RULES = '''Apply ONLY this finite draft policy, not additional legal knowledge.
Input states are YES, NO, UNKNOWN, CONFLICT. Do not change them or infer new facts.
AND: if any input is NO return NO; else if any is CONFLICT return CONFLICT;
else if any is UNKNOWN return UNKNOWN; otherwise YES.
OR: if any input is YES return YES; else if any is CONFLICT return CONFLICT;
else if any is UNKNOWN return UNKNOWN; otherwise NO.
NOT: YES becomes NO; NO becomes YES; UNKNOWN and CONFLICT stay unchanged.
scope = OR(consent_to_death, consent_to_risk_of_death)
causal_defect = OR(fear_caused_consent, misconception_caused_consent)
known_defect = AND(causal_defect, accused_knew_or_had_reason_to_believe_causal_defect)
invalidity = OR(known_defect, unable_to_understand_due_to_unsoundness_of_mind_or_intoxication)
clear = NOT(invalidity)
checklist = AND(age_above_18, victims_own_consent, scope, clear, act_matches_agreement)
Map checklist to assessment: YES -> ESTABLISHED_UNDER_DRAFT; NO -> BLOCKED;
UNKNOWN -> UNRESOLVED; CONFLICT -> REVIEW_CONFLICT.
Return JSON with steps (each of scope, causal_defect, known_defect, invalidity,
clear, checklist mapped to its state), assessment, and explanation (a short
justification). Do not return altered input facts. This is not a guilt decision.
'''


def cases():
    base = dict(zip(FIELDS, ['YES', 'YES', 'YES', 'UNKNOWN', 'NO', 'NO', 'UNKNOWN', 'NO', 'YES']))
    overrides = [
        {}, {FIELDS[0]: 'NO'}, {FIELDS[0]: 'UNKNOWN'}, {FIELDS[1]: 'CONFLICT'},
        {FIELDS[0]: 'NO', FIELDS[1]: 'CONFLICT'},
        {FIELDS[0]: 'NO', FIELDS[1]: 'UNKNOWN'},
        {FIELDS[4]: 'YES', FIELDS[6]: 'YES'},
        {FIELDS[4]: 'YES', FIELDS[6]: 'UNKNOWN'},
        {FIELDS[4]: 'YES', FIELDS[6]: 'NO'},
        {FIELDS[7]: 'YES'},
        {FIELDS[2]: 'NO', FIELDS[3]: 'YES'},
        {FIELDS[2]: 'NO', FIELDS[3]: 'UNKNOWN'},
        {FIELDS[2]: 'CONFLICT', FIELDS[3]: 'YES'},
        {FIELDS[4]: 'CONFLICT', FIELDS[6]: 'NO'},
        {FIELDS[4]: 'UNKNOWN', FIELDS[7]: 'YES'},
        {FIELDS[0]: 'UNKNOWN', FIELDS[1]: 'CONFLICT'},
    ]
    return [{'id': f'case_{i:02}', 'evidence': {**base, **changes}}
            for i, changes in enumerate(overrides, 1)]


def messages_for(case):
    return [{'role': 'system', 'content': RULES},
            {'role': 'user', 'content': json.dumps({'facts': case['evidence'],
               'question': 'What is the draft checklist assessment for these exact facts?'}, sort_keys=True)}]


def trace_for(facts):
    e = normalize(facts)
    rows = []
    def step(name, operation, operands):
        fn = {'AND': all_required, 'OR': either, 'NOT': lambda x: opposite(x)}[operation]
        value = fn(*operands.values())
        rows.append({'step': name, 'operation': operation,
                     'inputs': {k: v.name for k, v in operands.items()}, 'result': value.name})
        return value
    scope = step('scope', 'OR', {f: e[f] for f in FIELDS[2:4]})
    defect = step('causal_defect', 'OR', {f: e[f] for f in FIELDS[4:6]})
    known = step('known_defect', 'AND', {'causal_defect': defect, FIELDS[6]: e[FIELDS[6]]})
    invalid = step('invalidity', 'OR', {'known_defect': known, FIELDS[7]: e[FIELDS[7]]})
    clear = step('clear', 'NOT', {'invalidity': invalid})
    step('checklist', 'AND', {FIELDS[0]: e[FIELDS[0]], FIELDS[1]: e[FIELDS[1]],
                            'scope': scope, 'clear': clear, FIELDS[8]: e[FIELDS[8]]})
    return rows


def format_for(provider, model):
    if provider != 'groq' or model not in ('openai/gpt-oss-20b', 'openai/gpt-oss-120b'):
        return {'type': 'json_object'}
    def obj(properties):
        return {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}
    schema = obj({'steps': obj({s: {'type': 'string', 'enum': list(Evidence.__members__)} for s in STEPS}),
                  'assessment': {'type': 'string', 'enum': list(ASSESSMENTS.values())},
                  'explanation': {'type': 'string'}})
    return {'type': 'json_schema', 'json_schema': {'name': 'reasoning_comparison', 'strict': True, 'schema': schema}}


def capture(all_cases, output, provider, model, resume=False, budget=8192, client=None):
    config = PROVIDERS[provider]
    fmt = format_for(provider, model)
    checkpoint = output / 'responses.json'
    data = {'experiment': EXPERIMENT, 'spec_version': SPEC_VERSION, 'provider': provider,
            'model': model, 'origin': f'LIVE_{provider.upper()}_API', 'records': {}}
    if resume:
        saved = json.loads(checkpoint.read_text(encoding='utf-8'))
        if any(saved[k] != data[k] for k in data if k != 'records'):
            raise ValueError('Resume metadata differs')
        indexed = {c['id']: c for c in all_cases}
        for key, record in saved['records'].items():
            if key not in indexed or record['messages'] != messages_for(indexed[key]) or record['response_format'] != fmt:
                raise ValueError('Resume facts, rules or response format differ')
        data = saved
    if client is None and len(data['records']) < len(all_cases):
        key = os.getenv(config['key_env'], '').strip()
        if not key:
            raise RuntimeError(f"Set {config['key_env']} locally; no simulated fallback")
        from openai import OpenAI
        client = OpenAI(api_key=key, base_url=config['base_url'], timeout=60, max_retries=2)
    for case in all_cases:
        if case['id'] in data['records']:
            print('Reusing', case['id'], flush=True)
            continue
        print('Capturing', case['id'], flush=True)
        messages = messages_for(case)
        response = client.chat.completions.create(model=model, messages=messages,
                         response_format=fmt, max_completion_tokens=budget)
        choice = response.choices[0]
        try:
            if choice.finish_reason != 'stop' or getattr(choice.message, 'refusal', None):
                raise ValueError('Incomplete or refused')
            answer = json.loads(choice.message.content)
        except (TypeError, ValueError):
            answer = None
        data['records'][case['id']] = {'messages': messages, 'response_format': fmt,
            'max_completion_tokens': budget, 'captured_at': datetime.now(timezone.utc).isoformat(),
            'raw_response': response.model_dump(mode='json'), 'answer': answer}
        tmp = checkpoint.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, indent=2), encoding='utf-8')
        tmp.replace(checkpoint)
    return data


def judge(answer, trace, assessment):
    if (not isinstance(answer, dict) or set(answer) != {'steps', 'assessment', 'explanation'} or
        not isinstance(answer['steps'], dict) or set(answer['steps']) != set(STEPS) or
        any(not isinstance(v, str) or v not in Evidence.__members__ for v in answer['steps'].values()) or
        not isinstance(answer['assessment'], str) or answer['assessment'] not in ASSESSMENTS.values() or
        not isinstance(answer['explanation'], str)):
        return {'status': 'INVALID_RESPONSE', 'step_differences': []}
    differences = [{'step': row['step'], 'llm': answer['steps'][row['step']], 'calculated': row['result']}
                   for row in trace if answer['steps'][row['step']] != row['result']]
    return {'status': 'AGREE' if answer['assessment'] == assessment else 'DISAGREE',
            'step_differences': differences}


def render(report):
    esc = lambda value: html.escape(str(value))
    pre = lambda value: '<pre>' + esc(json.dumps(value, indent=2)) + '</pre>'
    out = ['<!doctype html><html lang="en"><meta charset="utf-8"><title>Identical-facts reasoning experiment</title>',
           '<style>body{font:16px system-ui;max-width:1100px;margin:40px auto;padding:20px}td,th{border:1px solid #ccc;padding:9px;text-align:left}table{border-collapse:collapse;width:100%}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5f9;padding:15px}details{margin:20px 0}</style>',
           '<h1>Same facts. Same rules. Independent answers.</h1><p>' + esc(report['origin']) + '</p>',
           '<p>No narrative extraction or evidence correction. The model receives no solver answer. '
           'These are draft-policy arithmetic tests, not legal validation.</p>', pre(report['summary']),
           '<table><tr><th>Case</th><th>LLM</th><th>cvc5</th><th>Comparison</th></tr>']
    for row in report['cases']:
        answer = row['llm_answer']
        out.append('<tr>' + ''.join('<td>'+esc(v)+'</td>' for v in [row['id'],
            answer.get('assessment', 'INVALID') if isinstance(answer, dict) else 'NOT RUN',
            row['solver']['assessment'], row['comparison']['status']]) + '</tr>')
    out.append('</table>')
    for row in report['cases']:
        out += ['<details><summary>'+esc(row['id'])+' — inspect reasoning</summary>',
                '<h2>Identical inputs</h2>', pre(row['facts']), '<h2>Model-provided justification and steps</h2>',
                pre(row['llm_answer']), '<h2>Calculated rule trace</h2><p>This is an evaluation of the encoded policy, '
                'cross-checked against cvc5’s final state; it is not a trace of cvc5’s internal search.</p>',
                '<table><tr><th>Step</th><th>Operation and inputs</th><th>Result</th><th>LLM step</th></tr>']
        for step in row['trace']:
            model_step = row['llm_answer'].get('steps', {}) if isinstance(row['llm_answer'], dict) else {}
            out.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in [step['step'],
                step['operation']+' '+json.dumps(step['inputs']), step['result'],
                model_step.get(step['step'], 'NOT AVAILABLE') if isinstance(model_step, dict) else 'INVALID'])+'</tr>')
        out += ['</table><h2>Comparison</h2>', pre(row['comparison']),
                '<p>Independent proof accepted: '+esc(row['solver']['solver_proof_independently_checked'])+'</p>',
                '<a href="'+esc(row['solver']['proof_file'])+'">Solver proof</a></details>']
    return '\n'.join(out)+'</html>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--provider', choices=PROVIDERS, default='groq')
    parser.add_argument('--model')
    parser.add_argument('--max-completion-tokens', type=int, default=8192)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.resume and not args.live:
        parser.error('--resume requires --live')
    if args.max_completion_tokens < 1:
        parser.error('Token budget must be positive')
    output = args.output or Path('data/output/reasoning_' + args.provider + ('_live' if args.live else '_preview'))
    output.mkdir(parents=True, exist_ok=True)
    all_cases = cases()
    (output/'inputs.json').write_text(json.dumps(all_cases, indent=2), encoding='utf-8')
    (output/'rules.txt').write_text(RULES, encoding='utf-8')
    captured = capture(all_cases, output, args.provider, args.model or PROVIDERS[args.provider]['model'],
                       args.resume, args.max_completion_tokens) if args.live else None
    rows = []
    for case in all_cases:
        solver = save_solver(case['evidence'], 'YES', case['id'], output)
        trace = trace_for(case['evidence'])
        if ASSESSMENTS[Evidence[trace[-1]['result']]] != solver['assessment']:
            raise RuntimeError('Calculated trace and solver disagree')
        answer = captured['records'][case['id']]['answer'] if captured else None
        comparison = judge(answer, trace, solver['assessment']) if captured else {'status':'NOT_RUN', 'step_differences':[]}
        rows.append({'id': case['id'], 'facts': case['evidence'], 'solver': solver,
                     'trace': trace, 'llm_answer': answer, 'comparison': comparison})
    summary = {status: sum(r['comparison']['status'] == status for r in rows)
               for status in ['AGREE', 'DISAGREE', 'INVALID_RESPONSE', 'NOT_RUN']}
    summary['cases_with_intermediate_step_differences'] = sum(bool(r['comparison']['step_differences']) for r in rows)
    report = {'experiment': EXPERIMENT, 'origin': captured['origin'] if captured else 'PREVIEW — LLM NOT RUN',
              'model': captured['model'] if captured else None, 'summary': summary, 'cases': rows}
    (output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    (output/'report.html').write_text(render(report), encoding='utf-8')
    print(json.dumps(summary, indent=2))
    print('Report:', output/'report.html')


if __name__ == '__main__':
    main()
