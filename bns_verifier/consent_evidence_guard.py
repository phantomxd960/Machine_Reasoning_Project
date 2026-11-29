"""Conservative review gate for explicitly opposed witness accounts.

This recognizes a small English grammar, not arbitrary testimony. It neither
weighs credibility nor resolves scope, timing or later adjudication. A match
requires review even when an LLM has selected a plausible supporting quotation.
No reference labels, scenario IDs or expected outcomes are used.
"""
import re


_SUBJECT = r'(?:the deceased|the victim)'
_AGREEMENT = r'(?:agreed|consented)'
_POSITIVE = rf'{_SUBJECT}\s+{_AGREEMENT}'
_NEGATIVE = rf"{_SUBJECT}\s+(?:(?:did not|didn't)\s+(?:agree|consent)|never\s+{_AGREEMENT})"
_FIRST = r'(?:one|a|the first)\s+witness'
_SECOND = r'(?:another(?:\s+witness)?|a second witness|the second witness)'
_REPORT = r'(?:says|states|reports|testifies)(?:\s+that)?'
_DENY = r'denies(?:\s+that)?'
# No loose token-distance matching: the two reports must explicitly describe
# the same deceased/victim within this constrained pair of clauses.
_PAIR = re.compile(
    rf'(?P<first>{_FIRST}\s+{_REPORT}\s+{_POSITIVE})\s*'
    rf'(?:;|,\s*but|\.\s+)\s*'
    rf'(?P<second>{_SECOND}\s+(?:{_DENY}\s+{_POSITIVE}|{_REPORT}\s+{_NEGATIVE}))'
    rf'\s*[.!?]?(?=\s|$)', re.IGNORECASE)


def consent_review_flags(narrative):
    """Return source-located review flags; never return accepted replacement facts."""
    flags = []
    for match in _PAIR.finditer(narrative):
        # Reject matches embedded in a conditional, negated or quoted statement.
        prefix = narrative[:match.start()].rstrip()
        if prefix and prefix[-1] not in '.!?':
            continue
        flags.append({
            'rule': 'explicit_opposed_consent_accounts_v1',
            'field': 'victims_own_consent',
            'action': 'REVIEW_REQUIRED',
            'reason': 'Opposing witness accounts of consent must not be silently resolved by extraction.',
            'supporting_account': match.group('first'),
            'opposing_account': match.group('second'),
            'source_span': [match.start(), match.end()],
            'source_text': match.group(0),
        })
    return flags
