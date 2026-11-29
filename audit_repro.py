"""Read-only audit probes; run with Python from the repository root."""
import json
from pathlib import Path
from types import SimpleNamespace
from bns_scenarios.benchmark_suite import get_benchmark_scenarios
from bns_fol.rules.pilot_rules import get_pilot_rules
from bns_fol.rules.generator import BNSFOLGenerator
from bns_verifier.engine import LegalVerificationEngine
from bns_verifier.fact_extractor import FactExtractor

engine = LegalVerificationEngine()
template = get_benchmark_scenarios()[0]
pf = ['CausesDeath(A, B)', 'IntentionToCauseDeath(A, B)']

def check(name, facts, target='Murder(A, B)', eng=engine):
    sc = template.model_copy(update={'facts': facts, 'proposed_conclusion': target})
    t = eng.verify_scenario(sc)
    return {'probe': name, 'verdict': t.computed_verdict.value,
            'rules': t.applicable_rules, 'missing': t.missing_facts}

out = [
    check('positive target control', pf),
    check('negated target', pf, '~Murder(A, B)'),
    check('derived contradiction', pf + ['~Murder(A, B)']),
    check('definitional contradiction',
          ['DishonestlyConcealsFact(A, B, Mortgage)', '~Deceives(A, B)',
           'FraudulentlyOrDishonestlyInducesDelivery(A, B, Money)'], 'Cheats(A, B)'),
    check('direct exception conclusion requires intermediate inference',
          ['VictimAboveAge18(B)', 'VictimConsentsToRiskOfDeath(B)'], 'ExceptedFromMurder(A, B)'),
]
rules = get_pilot_rules()
final = next(r for r in rules if r.rule_type == 'OFFENCE_FINAL')
extended = [r.model_copy(update={'premises': r.premises + ['Person(x)']}) if r is final else r for r in rules]
out.append(check('final rule with extra false premise', pf + ['~Person(A)'], eng=LegalVerificationEngine(extended)))

# The same logical fact set with the only satisfying property just beyond the cap.
facts = ['Deceives(A, B)'] + [f'~FraudulentlyOrDishonestlyInducesDelivery(A, B, P{i})' for i in range(256)]
good = 'FraudulentlyOrDishonestlyInducesDelivery(A, B, Good)'
out.append(check('valid witness last beyond binding cap', facts + [good], 'Cheats(A, B)'))
out.append(check('same facts valid witness first', [good] + facts, 'Cheats(A, B)'))

payload = {'facts': [{'fact': 'IntentionToCauseDeath(A, B)', 'evidence': 'A did not intend to kill B.'}]}
reply = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))])
client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kw: reply)))
ext = FactExtractor(client=client).extract('A did not intend to kill B.', ['A', 'B'], mode='grounded')
out.append({'probe': 'positive intention proposed from explicitly negative quote', 'accepted': ext.accepted, 'rejected': ext.rejected})

scenarios = get_benchmark_scenarios()
all_rules = BNSFOLGenerator().generate_all_rules()
summary = {'audited_base_commit': 'e57ed64dc5991ed91771e22ebae8d238016d7d61',
           'benchmark_correct': sum(engine.verify_scenario(s).verdict_matches_ground_truth for s in scenarios),
           'benchmark_total': len(scenarios), 'gold_rules': len(engine.rules),
           'total_generated_rules': len(all_rules), 'probes': out, 'stored_extraction_metrics': {}}
for name in ['fact_extraction_eval.json', 'fact_extraction_eval_gpt-4o.json']:
    data = json.loads((Path('data/output') / name).read_text(encoding='utf-8'))
    summary['stored_extraction_metrics'][name] = {
        'model': data.get('model'),
        'modes': {k: {key: v.get(key) for key in ['end_to_end_correct', 'end_to_end_accuracy_pct', 'unsafe_supported', 'mean_f1']}
                  for k, v in data.get('modes', {}).items()}}
print(json.dumps(summary, indent=2))
