"""Draft, incident-scoped Exception 5 checklist; not an adjudication of guilt.

Four evidence states are data, not contradictory classical assertions. This
separate cvc5 experiment does not change the production rules or their verdicts.
"""
from enum import IntEnum


class Evidence(IntEnum):
    YES = 0
    NO = 1
    UNKNOWN = 2
    CONFLICT = 3


FIELDS = (
    'age_above_18', 'victims_own_consent', 'consent_to_death', 'consent_to_risk_of_death',
    'fear_caused_consent', 'misconception_caused_consent',
    'accused_knew_or_had_reason_to_believe_causal_defect',
    'unable_to_understand_due_to_unsoundness_of_mind_or_intoxication',
    'act_matches_agreement',
)
SPEC_VERSION = 'exception5-draft-v2'
ASSESSMENTS = {Evidence.YES: 'ESTABLISHED_UNDER_DRAFT', Evidence.NO: 'BLOCKED',
               Evidence.UNKNOWN: 'UNRESOLVED', Evidence.CONFLICT: 'REVIEW_CONFLICT'}


def normalize(evidence):
    if not isinstance(evidence, dict) or set(evidence) - set(FIELDS):
        raise ValueError('Evidence must be a mapping containing only documented checklist fields')
    result = {}
    for key in FIELDS:
        value = evidence.get(key, 'UNKNOWN')
        if isinstance(value, Evidence):
            result[key] = value
        elif isinstance(value, str) and value in Evidence.__members__:
            result[key] = Evidence[value]
        else:
            raise ValueError(f'{key} must be YES, NO, UNKNOWN or CONFLICT')
    return result


def all_required(*states):
    """Draft AND policy: an established false condition blocks; preserve conflicts separately."""
    for state in (Evidence.NO, Evidence.CONFLICT, Evidence.UNKNOWN):
        if state in states:
            return state
    return Evidence.YES


def either(*states):
    for state in (Evidence.YES, Evidence.CONFLICT, Evidence.UNKNOWN):
        if state in states:
            return state
    return Evidence.NO


def opposite(state):
    return {Evidence.YES: Evidence.NO, Evidence.NO: Evidence.YES,
            Evidence.UNKNOWN: Evidence.UNKNOWN, Evidence.CONFLICT: Evidence.CONFLICT}[state]


def reference_assessment(evidence):
    """Independent procedural specification; no SMT terms or compiler calls."""
    e = normalize(evidence)
    consent_scope = either(e['consent_to_death'], e['consent_to_risk_of_death'])
    causal_defect = either(e['fear_caused_consent'], e['misconception_caused_consent'])
    known_defect = all_required(causal_defect, e['accused_knew_or_had_reason_to_believe_causal_defect'])
    invalidity = either(known_defect, e['unable_to_understand_due_to_unsoundness_of_mind_or_intoxication'])
    conditions = {'age_above_18': e['age_above_18'], 'victims_own_consent': e['victims_own_consent'],
                  'death_or_risk_scope': consent_scope, 'section28_clear': opposite(invalidity),
                  'act_matches_agreement': e['act_matches_agreement']}
    state = all_required(*conditions.values())
    return {'state': state.name, 'assessment': ASSESSMENTS[state],
            'section28_invalidity': invalidity.name,
            'conditions': {key: value.name for key, value in conditions.items()},
            'blocking_conditions': [key for key, value in conditions.items() if value == Evidence.NO],
            'unknown_evidence': [key for key, value in e.items() if value == Evidence.UNKNOWN],
            'conflicting_evidence': [key for key, value in e.items() if value == Evidence.CONFLICT]}


def verify_exception5(evidence, *, prima_facie='UNKNOWN', incident_id='pilot-incident', timeout_ms=2000):
    """Verify checklist output using cvc5; original facts require human assessment.

    No automatic mapping from an absent field to a failed judicial burden.
    No withdrawal rule or legal standard of proof is implemented.
    """
    e = normalize(evidence)
    if not isinstance(prima_facie, str) or prima_facie not in Evidence.__members__:
        raise ValueError('prima_facie must be an evidence state name')
    if not isinstance(incident_id, str) or not incident_id.strip():
        raise ValueError('incident_id must identify the single incident being assessed')
    if type(timeout_ms) is not int or timeout_ms < 1:
        raise ValueError('timeout_ms must be a positive integer')
    import cvc5
    from cvc5 import Kind, ProofFormat
    tm = cvc5.TermManager()
    solver = cvc5.Solver(tm)
    solver.setLogic('QF_LIA')
    solver.setOption('produce-models', 'true')
    solver.setOption('produce-proofs', 'true')
    solver.setOption('incremental', 'true')
    solver.setOption('tlimit-per', str(timeout_ms))
    constants = {state: tm.mkInteger(int(state)) for state in Evidence}
    atoms = {key: tm.mkConst(tm.getIntegerSort(), key) for key in FIELDS}
    assertions = []

    def assert_term(term):
        assertions.append(str(term))
        solver.assertFormula(term)

    def is_state(term, state):
        return tm.mkTerm(Kind.EQUAL, term, constants[state])

    def combine(terms, conjunction=True):
        # Independent SMT implementation of the documented precedence policy.
        first, fallback = ((Evidence.NO, Evidence.YES) if conjunction else (Evidence.YES, Evidence.NO))
        expr = constants[fallback]
        for state in (Evidence.UNKNOWN, Evidence.CONFLICT, first):
            condition = tm.mkTerm(Kind.OR, *[is_state(t, state) for t in terms])
            expr = tm.mkTerm(Kind.ITE, condition, constants[state], expr)
        return expr

    def negate(term):
        return tm.mkTerm(Kind.ITE, is_state(term, Evidence.YES), constants[Evidence.NO],
                         tm.mkTerm(Kind.ITE, is_state(term, Evidence.NO), constants[Evidence.YES], term))

    for key, state in e.items():
        assert_term(is_state(atoms[key], state))
    defect = combine([atoms['fear_caused_consent'], atoms['misconception_caused_consent']], False)
    known_defect = combine([defect, atoms['accused_knew_or_had_reason_to_believe_causal_defect']])
    invalidity = combine([known_defect, atoms['unable_to_understand_due_to_unsoundness_of_mind_or_intoxication']], False)
    scope = combine([atoms['consent_to_death'], atoms['consent_to_risk_of_death']], False)
    final = combine([atoms['age_above_18'], atoms['victims_own_consent'], scope,
                     negate(invalidity), atoms['act_matches_agreement']])
    output = tm.mkConst(tm.getIntegerSort(), 'exception_state')
    assert_term(tm.mkTerm(Kind.EQUAL, output, final))
    ref = reference_assessment(evidence)
    base = solver.checkSat()
    result = {'spec_version': SPEC_VERSION, 'legal_review_status': 'PENDING',
              'incident_id': incident_id, 'evidence': {k: v.name for k, v in e.items()},
              'prima_facie': prima_facie, 'reference': ref, 'cvc5_version': cvc5.__version__,
              'independent_semantic_check_passed': False,
              'solver_proof_independently_checked': False,
              'final_offence_verdict': 'NOT_ASSESSED', 'judicial_burden': 'NOT_ADJUDICATED',
              'assessment': 'INCONCLUSIVE', 'consistency_check': str(base)}
    if not base.isSat():
        result['reason'] = 'Evidence-state encoding was not shown satisfiable'
        return result
    actual = Evidence(int(solver.getValue(output).getIntegerValue()))
    if actual.name != ref['state']:
        raise RuntimeError('cvc5 disagrees with the independent checklist specification')
    assert_term(tm.mkTerm(Kind.NOT, is_state(output, actual)))
    uniqueness = solver.checkSat()
    result['alternative_state_check'] = str(uniqueness)
    if not uniqueness.isUnsat():
        result['reason'] = 'Could not establish a unique assessment'
        return result
    serialized = solver.proofToString(solver.getProof()[0], ProofFormat.ALETHE)
    proof_text = serialized.decode('utf-8') if isinstance(serialized, bytes) else serialized
    from bns_verifier.exception5_proof_checker import check_exception5_proof
    if not check_exception5_proof(proof_text, evidence, actual.name):
        raise RuntimeError('Independent Exception 5 proof checker rejected the solver proof')
    result.update(assessment=ASSESSMENTS[actual], independent_semantic_check_passed=True,
                  proof=proof_text, solver_proof_independently_checked=True,
                  proof_checker='exception5-alethe-subset-v2',
                  applicability=('CHECKLIST_ASSESSED' if prima_facie == 'YES' else
                                 'NOT_APPLICABLE_TO_ESTABLISHED_OFFENCE' if prima_facie == 'NO' else
                                 'REVIEW_PRIMA_FACIE_CONFLICT' if prima_facie == 'CONFLICT' else
                                 'PRIMA_FACIE_NOT_ESTABLISHED'))
    result['smt2'] = '\n'.join(['(set-logic QF_LIA)', '(set-option :produce-proofs true)',
        *[f'(declare-fun {name} () Int)' for name in (*FIELDS, 'exception_state')],
        *[f'(assert {a})' for a in assertions], '(check-sat)', '(get-proof)']) + '\n'
    return result
