"""Independently replay saved Exception 5 proofs without importing cvc5."""
import argparse
import json
from pathlib import Path
from bns_verifier.exception5_proof_checker import check_exception5_proof
from bns_verifier.exception5_pilot import Evidence, ASSESSMENTS, SPEC_VERSION, reference_assessment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', type=Path, default=Path('data/output/exception5_pilot/results.json'))
    args = parser.parse_args()
    records = json.loads(args.results.read_text(encoding='utf-8'))
    failures = []
    for name, record in records.items():
        try:
            if record['spec_version'] != SPEC_VERSION:
                raise ValueError('unsupported specification version; do not reinterpret archived inputs')
            claim = record['reference']['state']
            path = (args.results.parent / record['proof_file']).resolve()
            if path.parent != args.results.parent.resolve():
                raise ValueError('proof must be in the results directory')
            valid = (record['reference'] == reference_assessment(record['evidence']) and
                     record['assessment'] == ASSESSMENTS[Evidence[claim]] and
                     check_exception5_proof(path.read_text(encoding='utf-8'), record['evidence'], claim))
        except (KeyError, ValueError, OSError, TypeError):
            valid = False
        print(f'{name}: {"PASS" if valid else "FAIL"}')
        if not valid:
            failures.append(name)
    if not records or failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
