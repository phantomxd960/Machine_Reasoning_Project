"""Export illustrative draft Exception 5 assessments, SMT inputs and proofs."""
import argparse
import json
from pathlib import Path
from bns_verifier.exception5_pilot import verify_exception5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('data/output/exception5_pilot'))
    args = parser.parse_args()
    base = dict(age_above_18='YES', victims_own_consent='YES', consent_to_death='YES',
                consent_to_risk_of_death='UNKNOWN', fear_caused_consent='NO',
                misconception_caused_consent='NO', accused_knew_or_had_reason_to_believe_causal_defect='UNKNOWN',
                unable_to_understand_due_to_unsoundness_of_mind_or_intoxication='NO', act_matches_agreement='YES')
    cases = {
        'conditions_established': {},
        'age_unknown': {'age_above_18': 'UNKNOWN'},
        'age_false_consent_unknown': {'age_above_18': 'NO', 'victims_own_consent': 'UNKNOWN'},
        'age_false_consent_conflict': {'age_above_18': 'NO', 'victims_own_consent': 'CONFLICT'},
        'fear_with_known_cause': {'fear_caused_consent': 'YES', 'accused_knew_or_had_reason_to_believe_causal_defect': 'YES'},
        'fear_knowledge_unknown': {'fear_caused_consent': 'YES'},
        'incapacity': {'unable_to_understand_due_to_unsoundness_of_mind_or_intoxication': 'YES'},
    }
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, changes in cases.items():
        result = verify_exception5({**base, **changes}, prima_facie='YES', incident_id=name)
        for field, extension in [('proof', 'alethe'), ('smt2', 'smt2')]:
            if field in result:
                filename = f'{name}.{extension}'
                (args.output / filename).write_text(result.pop(field), encoding='utf-8')
                result[field + '_file'] = filename
        results[name] = result
        print(f"{name}: {result['assessment']}; conflicts={result['reference']['conflicting_evidence']}")
    (args.output / 'results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
