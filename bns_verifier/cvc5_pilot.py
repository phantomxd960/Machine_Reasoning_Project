"""Isolated Section 101(a) experiment; does not replace LegalVerificationEngine.

Only CausesDeath / IntentionToCauseDeath facts for one named pair are accepted.
The target is PrimaFacieMurder for that pair. No defence defaults or final liability.
"""
import re
from dataclasses import asdict, dataclass
from itertools import product
from bns_verifier.pilot_proof_checker import check_proof


RULE_ID = 'RULE-BNS-101-CL-A'
SPEC_VERSION = '101a-implication-v1'
PREDICATES = ('CausesDeath', 'IntentionToCauseDeath')


def parse_evidence(facts, accused='A', victim='B'):
    if not all(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', x) for x in (accused, victim)):
        raise ValueError('Actors must be simple symbolic identifiers')
    values = []
    for fact in facts:
        if not isinstance(fact, str):
            raise ValueError('Facts must be strings')
        m = re.fullmatch(r'\s*([~¬]?)\s*(CausesDeath|IntentionToCauseDeath)\(\s*([A-Za-z][A-Za-z0-9_]*)\s*,\s*([A-Za-z][A-Za-z0-9_]*)\s*\)\s*', fact)
        if not m or (m[3], m[4]) != (accused, victim):
            raise ValueError(f'Outside pilot scope: {fact}')
        values.append((PREDICATES.index(m[2]), not bool(m[1])))
    return values


def truth_table_certificate(facts, accused='A', victim='B'):
    """Independent reference semantics: enumerate every valuation of D, I, Q.

    No cvc5 terms, compiler helpers or solver results are used here. The shared
    evidence parser remains part of the trusted input boundary.
    """
    evidence = parse_evidence(facts, accused, victim)
    models = [list(row) for row in product((False, True), repeat=3)
              if not (row[0] and row[1] and not row[2])
              and all(row[index] == value for index, value in evidence)]
    verdict = ('CONFLICTING' if not models else
               'SUPPORTED' if all(row[2] for row in models) else
               'REFUTED' if all(not row[2] for row in models) else 'UNDETERMINED')
    return {'spec_version': SPEC_VERSION, 'columns': ['death', 'intent', 'prima_facie'],
            'models': models, 'verdict': verdict}


def check_certificate(facts, certificate, accused='A', victim='B'):
    """Exhaustive semantic certificate check, NOT an Alethe proof checker."""
    return certificate == truth_table_certificate(facts, accused, victim)


@dataclass
class PilotResult:
    verdict: str
    conclusion: str
    facts: list
    checks: dict
    proof_artifacts: dict
    smt_artifacts: dict
    witnesses: dict
    certificate: dict
    independent_semantic_check_passed: bool
    cvc5_version: str
    explanation: str
    solver_proof_independently_checked: bool = False

    def to_dict(self):
        return asdict(self)


def verify(facts, accused='A', victim='B', timeout_ms=2000):
    """Consistency first, then entailment/refutation checks in classical logic."""
    evidence = parse_evidence(facts, accused, victim)
    if not isinstance(timeout_ms, int) or timeout_ms < 1:
        raise ValueError('timeout_ms must be a positive integer')
    try:
        import cvc5
        from cvc5 import Kind, ProofFormat
    except ImportError as exc:
        raise RuntimeError('Install requirements-cvc5.txt to run the optional pilot') from exc

    checks, proofs, scripts, witnesses = {}, {}, {}, {}

    def solve(label, query_value=None):
        tm = cvc5.TermManager()
        solver = cvc5.Solver(tm)
        solver.setLogic('QF_UF')
        solver.setOption('produce-proofs', 'true')
        solver.setOption('produce-models', 'true')
        solver.setOption('tlimit-per', str(timeout_ms))
        atoms = [tm.mkConst(tm.getBooleanSort(), name) for name in ('D', 'I', 'Q')]
        solver.assertFormula(tm.mkTerm(Kind.IMPLIES, tm.mkTerm(Kind.AND, *atoms[:2]), atoms[2]))
        lines = ['(set-logic QF_UF)', '(set-option :produce-proofs true)',
                 '; D=CausesDeath, I=IntentionToCauseDeath, Q=PrimaFacieMurder',
                 *[f'(declare-fun {name} () Bool)' for name in ('D', 'I', 'Q')],
                 '(assert (=> (and D I) Q))']
        for index, value in evidence:
            atom = atoms[index]
            solver.assertFormula(atom if value else tm.mkTerm(Kind.NOT, atom))
            name = ('D', 'I')[index]
            lines.append(f'(assert {name if value else "(not " + name + ")"})')
        if query_value is not None:
            solver.assertFormula(atoms[2] if query_value else tm.mkTerm(Kind.NOT, atoms[2]))
            lines.append('(assert Q)' if query_value else '(assert (not Q))')
        result = solver.checkSat()
        status = 'sat' if result.isSat() else 'unsat' if result.isUnsat() else 'unknown'
        checks[label] = status
        lines.append('(check-sat)')
        if result.isUnsat():
            proof = solver.getProof()[0]
            serialized = solver.proofToString(proof, ProofFormat.ALETHE)
            proofs[label] = serialized.decode('utf-8') if isinstance(serialized, bytes) else serialized
            if not check_proof(proofs[label], evidence, query_value):
                raise RuntimeError(f'Independent Boolean proof checker rejected {label}')
            lines.append('(get-proof)')
        elif result.isSat():
            witnesses[label] = {name: solver.getValue(atom).getBooleanValue()
                                for name, atom in zip(('D', 'I', 'Q'), atoms)}
        else:
            checks[label + '_reason'] = str(result.getUnknownExplanation())
        scripts[label] = '\n'.join(lines) + '\n'
        return status

    consistency = solve('consistency')
    if consistency == 'unsat':
        verdict = 'CONFLICTING'
    elif consistency == 'unknown':
        verdict = 'INCONCLUSIVE'
    else:
        against = solve('negated_query', False)
        if against == 'unsat':
            verdict = 'SUPPORTED'
        else:
            positive = solve('positive_query', True)
            verdict = ('REFUTED' if positive == 'unsat' else
                       'UNDETERMINED' if against == positive == 'sat' else 'INCONCLUSIVE')

    certificate = truth_table_certificate(facts, accused, victim)
    checked = verdict == certificate['verdict'] and check_certificate(facts, certificate, accused, victim)
    explanations = {
        'SUPPORTED': 'Death and intention entail prima facie murder under the single encoded implication.',
        'UNDETERMINED': 'Both Q and not-Q have consistent models. Missing or false premises do not prove not-Q.',
        'CONFLICTING': 'The supplied assumptions are inconsistent; no legal conclusion is issued.',
        'REFUTED': 'The encoded assumptions entail the negation of Q.',
        'INCONCLUSIVE': 'cvc5 did not finish a required decision; no definitive result is issued.',
    }
    if verdict != 'INCONCLUSIVE' and not checked:
        raise RuntimeError('cvc5 result disagrees with independent exhaustive semantics')
    return PilotResult(verdict, f'PrimaFacieMurder({accused}, {victim})', list(facts), checks,
                       proofs, scripts, witnesses, certificate, checked, cvc5.__version__, explanations[verdict],
                       solver_proof_independently_checked=bool(proofs))
