"""
Level 1: reading errors. Compare LLM-extracted facts with the hand-written facts.

Every difference gets one label, and is tested for its effect on the verdict: the engine
is rerun with that one error repaired. An error "changes the verdict" when repairing it
alone changes what the engine concludes.

Labels (the reading-side counterparts of the proof checker's fact errors):

  FABRICATED_FACT      states a fact the hand-written facts leave unstated
  CONCLUSION_AS_FACT   states a rule conclusion (e.g. Deceives) as if it were read in the text
  MISSED_FACT          leaves out a stated fact
  WRONG_POLARITY       states the fact, but TRUE instead of FALSE or the reverse
  CONFLICT_COLLAPSED   the fact is stated both ways, but only one side was extracted
  INVENTED_CONFLICT    extracted both ways, but the hand-written facts state one side
  WRONG_PREDICATE      a stated fact written with a different predicate (same people)
  WRONG_ARGUMENTS      right predicate, wrong or swapped people
  WRONG_CONSTANT       right predicate and people, different constant (Religion vs ReligiousCommunity)

Person(...) facts are ignored: the pipeline adds them deterministically.
"""
from collections import Counter
from typing import Dict, List, Optional, Tuple

from bns_fol.rules.pilot_rules import get_pilot_rules
from bns_fol.semantics.model import format_atom, parse_literal
from bns_scenarios.schema import LegalScenario, LegalVerdict
from bns_verifier.engine import LegalVerificationEngine

T, F, U, C = "TRUE", "FALSE", "UNKNOWN", "CONFLICT"

FACT_ERROR_TYPES = {
    "FABRICATED_FACT": "States a fact the scenario does not state.",
    "CONCLUSION_AS_FACT": "States a rule conclusion as if it were read in the text.",
    "MISSED_FACT": "Leaves out a stated fact.",
    "WRONG_POLARITY": "Right fact, opposite truth value.",
    "CONFLICT_COLLAPSED": "Fact stated both ways, only one side extracted.",
    "INVENTED_CONFLICT": "Extracted both ways, but stated only one way.",
    "WRONG_PREDICATE": "Stated fact written with a different predicate.",
    "WRONG_ARGUMENTS": "Right predicate, wrong or swapped people.",
    "WRONG_CONSTANT": "Right predicate and people, different constant name.",
}

_CONCLUSION_PREDICATES = {parse_literal(r.conclusion)[1] for r in get_pilot_rules()
                          if r.formalization_level == "GOLD"}


def _values(literals: List[str]) -> Dict[str, str]:
    """Literal list -> {atom: TRUE/FALSE/CONFLICT}, ignoring Person(...)."""
    pos, neg = set(), set()
    for lit in literals:
        is_neg, pred, args = parse_literal(lit)
        if pred == "Person":
            continue
        (neg if is_neg else pos).add(format_atom(pred, args))
    return {a: (C if a in pos and a in neg else T if a in pos else F) for a in pos | neg}


def _split(atom: str, actors: List[str]) -> Tuple[str, Tuple[str, ...], Tuple[str, ...], int]:
    _, pred, args = parse_literal(atom)
    people = tuple(a for a in args if a in actors)
    others = tuple(a for a in args if a not in actors)
    return pred, people, others, len(args)


def classify_fact_errors(extracted: List[str], gold: List[str], actors: List[str]) -> List[Dict]:
    """One entry per reading error: {error, atoms, gold, extracted}."""
    ev, gv = _values(extracted), _values(gold)
    errors, missed, fabricated = [], [], []

    for atom in sorted(set(ev) | set(gv)):
        g, e = gv.get(atom, U), ev.get(atom, U)
        if g == e:
            continue
        if g == U:
            fabricated.append(atom)
        elif e == U:
            missed.append(atom)
        elif g == C:
            errors.append({"error": "CONFLICT_COLLAPSED", "atoms": [atom], "gold": g, "extracted": e})
        elif e == C:
            errors.append({"error": "INVENTED_CONFLICT", "atoms": [atom], "gold": g, "extracted": e})
        else:
            errors.append({"error": "WRONG_POLARITY", "atoms": [atom], "gold": g, "extracted": e})

    # Pair a missed fact with a fabricated one when they are clearly the same fact written
    # differently. Most specific pairing first.
    def pair(label, same):
        for m in list(missed):
            for f in list(fabricated):
                if gv[m] == ev[f] and same(_split(m, actors), _split(f, actors)):
                    errors.append({"error": label, "atoms": [m, f], "gold": f"{m} = {gv[m]}",
                                   "extracted": f"{f} = {ev[f]}"})
                    missed.remove(m)
                    fabricated.remove(f)
                    break

    pair("WRONG_CONSTANT", lambda a, b: a[0] == b[0] and a[1] == b[1] and a[3] == b[3] and a[2] != b[2])
    pair("WRONG_ARGUMENTS", lambda a, b: a[0] == b[0] and a[3] == b[3] and a[1] != b[1])
    pair("WRONG_PREDICATE", lambda a, b: a[0] != b[0] and a[1] == b[1] and a[3] == b[3] and a[1])

    for atom in fabricated:
        label = "CONCLUSION_AS_FACT" if parse_literal(atom)[1] in _CONCLUSION_PREDICATES else "FABRICATED_FACT"
        errors.append({"error": label, "atoms": [atom], "gold": U, "extracted": ev[atom]})
    for atom in missed:
        errors.append({"error": "MISSED_FACT", "atoms": [atom], "gold": gv[atom], "extracted": U})
    return errors


def _literals_for(atom: str, value: str) -> List[str]:
    return {T: [atom], F: ["~" + atom], C: [atom, "~" + atom]}.get(value, [])


def repair(extracted: List[str], gold: List[str], error: Dict) -> List[str]:
    """Extracted facts with this one error fixed (its atoms take their hand-written values)."""
    gv = _values(gold)
    atoms = set(error["atoms"])
    kept = [lit for lit in extracted if format_atom(*parse_literal(lit)[1:]) not in atoms]
    for atom in error["atoms"]:
        kept += _literals_for(atom, gv.get(atom, U))
    return kept


def analyse_scenario(scenario: LegalScenario, extracted: List[str],
                     engine: Optional[LegalVerificationEngine] = None) -> Dict:
    engine = engine or LegalVerificationEngine()

    def verdict(facts):
        return engine.verify_scenario(scenario.model_copy(update={"facts": facts})).computed_verdict.value

    gold_verdict = scenario.ground_truth_verdict.value
    got = verdict(extracted)
    errors = classify_fact_errors(extracted, scenario.facts, scenario.actors)
    for err in errors:
        fixed = verdict(repair(extracted, scenario.facts, err))
        err["verdict_if_fixed"] = fixed
        err["changes_verdict"] = fixed != got
        err["fixes_verdict"] = got != gold_verdict and fixed == gold_verdict
    return {
        "scenario_id": scenario.scenario_id,
        "gold_verdict": gold_verdict,
        "verdict_from_extracted": got,
        "verdict_correct": got == gold_verdict,
        "unsafe_supported": got == LegalVerdict.SUPPORTED.value and gold_verdict != LegalVerdict.SUPPORTED.value,
        "errors": errors,
        "verdict_changing_errors": [e for e in errors if e["changes_verdict"]],
    }


def summarise(rows: List[Dict]) -> Dict:
    all_err = [e for r in rows for e in r["errors"]]
    changing = [e for e in all_err if e["changes_verdict"]]
    wrong = [r for r in rows if not r["verdict_correct"]]
    return {
        "scenarios": len(rows),
        "verdict_correct": len(rows) - len(wrong),
        "unsafe_supported": sum(r["unsafe_supported"] for r in rows),
        "scenarios_with_any_reading_error": sum(bool(r["errors"]) for r in rows),
        "right_verdict_despite_reading_errors": sum(r["verdict_correct"] and bool(r["errors"]) for r in rows),
        # Right verdict, but repairing one error alone breaks it: two errors cancel out.
        "right_verdict_by_cancelling_errors": sum(r["verdict_correct"] and bool(r["verdict_changing_errors"])
                                                  for r in rows),
        "wrong_verdicts_fixed_by_one_repair": sum(any(e["fixes_verdict"] for e in r["errors"]) for r in wrong),
        "reading_errors": len(all_err),
        "verdict_changing_errors": len(changing),
        "errors_by_type": dict(Counter(e["error"] for e in all_err).most_common()),
        "verdict_changing_by_type": dict(Counter(e["error"] for e in changing).most_common()),
    }
