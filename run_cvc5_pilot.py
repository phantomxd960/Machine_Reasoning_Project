"""Run a reproducible pilot and export results, SMT inputs, and solver proofs."""
import argparse
import json
from pathlib import Path
from bns_verifier.cvc5_pilot import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('data/output/cvc5_pilot'))
    args = parser.parse_args()
    cases = {
        'supported': ['CausesDeath(A, B)', 'IntentionToCauseDeath(A, B)'],
        'missing_intent': ['CausesDeath(A, B)'],
        'false_intent': ['CausesDeath(A, B)', '~IntentionToCauseDeath(A, B)'],
        'conflicting_death': ['CausesDeath(A, B)', '~CausesDeath(A, B)'],
        'empty_evidence': [],
    }
    args.output.mkdir(parents=True, exist_ok=True)
    results = {}
    for name, facts in cases.items():
        result = verify(facts).to_dict()
        for kind, suffix in [('proof_artifacts', 'alethe'), ('smt_artifacts', 'smt2')]:
            artifacts = result.pop(kind)
            result[kind] = {}
            for check, content in artifacts.items():
                filename = f'{name}_{check}.{suffix}'
                (args.output / filename).write_text(content, encoding='utf-8')
                result[kind][check] = filename
        results[name] = result
        print(f"{name}: {result['verdict']} (independent semantics: {result['independent_semantic_check_passed']})")
    (args.output / 'results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
