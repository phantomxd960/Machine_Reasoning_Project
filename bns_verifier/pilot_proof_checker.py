"""Small exhaustive Boolean checker for the pilot's Alethe proof subset.

Not a general Alethe implementation or a formally verified checker. It verifies
each step's semantic consequence over all eight D/I/Q valuations, authorized
assumptions, and a final empty clause. Unsupported constructs fail closed.
"""
import itertools
import re


def check_proof(text, evidence, query_value=None):
    """Evidence is a list of (0=death/1=intent, Boolean value) pairs."""
    try:
        tokens = re.findall(r'\(|\)|[^\s()]+', text)
        position = 0

        def read():
            nonlocal position
            token = tokens[position]
            position += 1
            if token == ')':
                raise ValueError('unexpected close')
            if token != '(':
                return token
            result = []
            while tokens[position] != ')':
                result.append(read())
            position += 1
            return result

        commands = read()
        if position != len(tokens) or not isinstance(commands, list):
            return False
        names, steps = {}, {}
        allowed = [('=>', ('and', 'D', 'I'), 'Q')]
        for index, value in evidence:
            atom = ('D', 'I')[index]
            allowed.append(atom if value else ('not', atom))
        if query_value is not None:
            allowed.append('Q' if query_value else ('not', 'Q'))

        def normalize(node):
            if isinstance(node, str):
                if node in ('D', 'I', 'Q'):
                    return node
                return names[node]  # unknown symbols fail closed
            if node[0] == '!':
                if len(node) != 4 or node[2] != ':named' or node[3] in names:
                    raise ValueError('unsupported annotation')
                formula = normalize(node[1])
                names[node[3]] = formula
                return formula
            op = node[0]
            if op not in ('not', 'and', 'or', '=>', 'cl'):
                raise ValueError('unsupported formula')
            if (op == 'not' and len(node) != 2) or (op == '=>' and len(node) != 3):
                raise ValueError('arity')
            return tuple([op] + [normalize(part) for part in node[1:]])

        def evaluate(formula, row):
            if isinstance(formula, str):
                return row[('D', 'I', 'Q').index(formula)]
            op, *parts = formula
            values = [evaluate(part, row) for part in parts]
            if op == 'not':
                return not values[0]
            if op == 'and':
                return all(values)
            if op in ('or', 'cl'):
                return any(values)
            return not values[0] or values[1]

        final = None
        for command in commands:
            kind, identifier, node, *options = command
            if identifier in steps:
                return False
            formula = normalize(node)
            if kind == 'assume':
                if options or formula not in allowed:
                    return False
            elif kind == 'step':
                if len(options) % 2:
                    return False
                opts = dict(zip(options[::2], options[1::2]))
                if (set(opts) - {':rule', ':premises'} or
                        opts.get(':rule') not in {'implies_pos', 'and_neg', 'resolution', 'reordering', 'contraction'}):
                    return False
                premises = [steps[p] for p in opts.get(':premises', [])]
                for row in itertools.product((False, True), repeat=3):
                    if all(evaluate(p, row) for p in premises) and not evaluate(formula, row):
                        return False
            else:
                return False
            steps[identifier] = formula
            final = (kind, formula)
        return final == ('step', ('cl',))
    except (IndexError, KeyError, ValueError, TypeError, RecursionError):
        return False
