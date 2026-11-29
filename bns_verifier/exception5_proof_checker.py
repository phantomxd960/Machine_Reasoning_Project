"""Independent, fail-closed checker for the Exception 5 Alethe subset.

No cvc5 calls. Checks authorized assumptions, typed equality/congruence,
ground evaluation and propositional consequences. Not a formally verified
checker or a general integer arithmetic/Alethe implementation.
"""
import itertools
import re
from functools import lru_cache


def expected_assumptions(evidence, claimed_state):
    # Input normalization and the field vocabulary are the shared trust boundary.
    # The policy term is reconstructed here, not taken from the SMT compiler.
    from bns_verifier.exception5_pilot import normalize, FIELDS, Evidence
    values = normalize(evidence)
    if not isinstance(claimed_state, str) or claimed_state not in Evidence.__members__:
        raise ValueError('invalid claimed state')

    def combine(children, conjunction):
        decisive, fallback = ('1', '0') if conjunction else ('0', '1')
        tests = lambda state: tuple(['or'] + [('=', child, state) for child in children])
        return ('ite', tests(decisive), decisive,
                ('ite', tests('3'), '3', ('ite', tests('2'), '2', fallback)))

    defect = combine(['fear_caused_consent', 'misconception_caused_consent'], False)
    known = combine([defect, 'accused_knew_or_had_reason_to_believe_causal_defect'], True)
    invalid = combine([known, 'unable_to_understand_due_to_unsoundness_of_mind_or_intoxication'], False)
    clear = ('ite', ('=', invalid, '0'), '1', ('ite', ('=', invalid, '1'), '0', invalid))
    scope = combine(['consent_to_death', 'consent_to_risk_of_death'], False)
    policy = combine(['age_above_18', 'victims_own_consent', scope, clear, 'act_matches_agreement'], True)
    return ([('=', key, str(int(values[key]))) for key in FIELDS] +
            [('=', 'exception_state', policy),
             ('not', ('=', 'exception_state', str(int(Evidence[claimed_state]))))])


def check_exception5_proof(text, evidence, claimed_state):
    """Return False on unsupported syntax, invalid steps or mismatched inputs."""
    try:
        from bns_verifier.exception5_pilot import FIELDS
        if not isinstance(text, str) or len(text) > 1_000_000:
            return False
        authorized = expected_assumptions(evidence, claimed_state)
        variables = set(FIELDS) | {'exception_state'}
        tokens = re.findall(r'\(|\)|"[^"\\]*"|[^\s()]+', text)
        position = 0

        def read(depth=0):
            nonlocal position
            if depth > 200:
                raise ValueError('nesting limit')
            token = tokens[position]
            position += 1
            if token == ')':
                raise ValueError('unexpected close')
            if token != '(':
                return token
            parts = []
            while tokens[position] != ')':
                parts.append(read(depth + 1))
            position += 1
            return parts

        commands = read()
        if position != len(tokens) or not isinstance(commands, list) or len(commands) > 5000:
            return False
        aliases, proved = {}, {}

        @lru_cache(maxsize=None)
        def sort(term):
            if isinstance(term, str):
                if term in ('true', 'false'):
                    return 'Bool'
                if term in variables or re.fullmatch(r'[0-9]+', term):
                    return 'Int'
                raise ValueError('unknown symbol')
            op, *args = term
            types = [sort(arg) for arg in args]
            if op == '=' and len(args) == 2 and types[0] == types[1]:
                return 'Bool'
            if op == 'not' and types == ['Bool']:
                return 'Bool'
            if op in ('or', 'and', 'cl') and all(t == 'Bool' for t in types):
                return 'Bool'
            if op == 'ite' and len(args) == 3 and types[0] == 'Bool' and types[1] == types[2]:
                return types[1]
            raise ValueError('unsupported or ill-typed expression')

        def normalize(node):
            if isinstance(node, str):
                if node in aliases:
                    return aliases[node]
                sort(node)
                return node
            if node[0] == '!':
                if (len(node) != 4 or node[2] != ':named' or
                        not isinstance(node[3], str) or not node[3].startswith('@p_') or node[3] in aliases):
                    raise ValueError('invalid annotation')
                value = normalize(node[1])
                aliases[node[3]] = value
                return value
            value = tuple([node[0]] + [normalize(x) for x in node[1:]])
            sort(value)
            return value

        def equality(clause):
            if len(clause) != 1 or not isinstance(clause[0], tuple) or clause[0][0] != '=':
                raise ValueError('expected unit equality')
            return clause[0][1:]

        @lru_cache(maxsize=None)
        def evaluate_ground(term):
            if isinstance(term, str):
                if term == 'true':
                    return True
                if term == 'false':
                    return False
                if term in variables:
                    raise ValueError('rewrite is not ground')
                return int(term)
            op, *args = term
            vals = [evaluate_ground(a) for a in args]
            if op == '=':
                return vals[0] == vals[1]
            if op == 'not':
                return not vals[0]
            if op in ('or', 'cl'):
                return any(vals)
            if op == 'and':
                return all(vals)
            if op == 'ite':
                return vals[1] if vals[0] else vals[2]
            raise ValueError('unsupported evaluation')

        def propositional_consequence(premises, conclusion):
            # Treat non-negated subformulas as opaque propositional atoms. This
            # is conservative: no integer semantics is assumed by resolution.
            def literal(term):
                positive = True
                while isinstance(term, tuple) and term[0] == 'not':
                    positive = not positive
                    term = term[1]
                return term, positive
            clauses = [[literal(t) for t in c] for c in premises + [conclusion]]
            atoms = list(dict.fromkeys(a for c in clauses for a, _ in c if a not in ('true', 'false')))
            if len(atoms) > 12:
                return False
            for row in itertools.product((False, True), repeat=len(atoms)):
                valuation = dict(zip(atoms, row))
                valuation.update({'true': True, 'false': False})
                values = [any(valuation[a] == sign for a, sign in c) for c in clauses]
                if all(values[:-1]) and not values[-1]:
                    return False
            return True

        final = None
        for command in commands:
            kind, identifier, node, *options = command
            if not isinstance(identifier, str) or identifier in proved:
                return False
            term = normalize(node)
            if sort(term) != 'Bool':
                return False
            if kind == 'assume':
                if options or term not in authorized:
                    return False
                clause = [term]
            elif kind == 'step':
                if not isinstance(term, tuple) or term[0] != 'cl' or len(options) % 2:
                    return False
                keys = options[::2]
                if len(set(keys)) != len(keys):
                    return False
                opts = dict(zip(keys, options[1::2]))
                if set(opts) - {':rule', ':premises', ':args'}:
                    return False
                rule = opts.get(':rule')
                refs = opts.get(':premises', [])
                if not isinstance(refs, list):
                    return False
                premises = [proved[p] for p in refs]
                clause = list(term[1:])
                if rule == 'rare_rewrite':
                    if premises or opts.get(':args') != ['"evaluate"']:
                        return False
                    left, right = equality(clause)
                    valid = evaluate_ground(left) == evaluate_ground(right)
                else:
                    if ':args' in opts:
                        return False
                    if rule == 'refl':
                        left, right = equality(clause)
                        valid = not premises and left == right
                    elif rule == 'symm':
                        valid = len(premises) == 1 and equality(clause) == equality(premises[0])[::-1]
                    elif rule == 'trans':
                        left, right = equality(clause)
                        cursor = left
                        for premise in premises:
                            a, b = equality(premise)
                            if a != cursor:
                                raise ValueError('broken equality chain')
                            cursor = b
                        valid = bool(premises) and cursor == right
                    elif rule == 'cong':
                        left, right = equality(clause)
                        valid = (isinstance(left, tuple) and isinstance(right, tuple) and
                                 left[0] == right[0] and len(left) == len(right) and
                                 len(premises) == len(left) - 1 and
                                 all(equality(p) == (a, b) for p, a, b in zip(premises, left[1:], right[1:])))
                    elif rule == 'equiv_pos2':
                        # not(A=B) or not A or B, where A and B are Boolean.
                        valid = False
                        if len(clause) == 3 and not premises:
                            first, second, b = clause
                            if (isinstance(first, tuple) and first[0] == 'not' and
                                    isinstance(first[1], tuple) and first[1][0] == '='):
                                a, rhs = first[1][1:]
                                valid = sort(a) == 'Bool' and rhs == b and second == ('not', a)
                    elif rule == 'false':
                        valid = not premises and clause == [('not', 'false')]
                    elif rule in ('resolution', 'reordering', 'contraction'):
                        valid = propositional_consequence(premises, clause)
                    else:
                        return False
                if not valid:
                    return False
            else:
                return False
            proved[identifier] = clause
            final = (kind, clause)
        return final == ('step', [])
    except (IndexError, KeyError, ValueError, TypeError, RecursionError):
        return False
