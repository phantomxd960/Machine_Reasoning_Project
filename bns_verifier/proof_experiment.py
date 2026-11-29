"""
Section 101 proof experiment: reference proofs, error injection, and LLM prompts.

  reference_proof(facts, query)  a correct step-by-step proof, built from ground truth
  MUTATIONS                      operators that insert one known error into a correct proof
  run_mutation_suite()           checks that the checker finds each inserted error
  build_messages(scenario)       the prompt that asks an LLM to write the proof

The mutation suite tests the CHECKER, not any LLM: every error is inserted by code.
"""
import copy
from typing import Callable, Dict, List, Optional, Tuple

from bns_scenarios.benchmark_suite import get_benchmark_scenarios
from bns_verifier.llm_proof_checker import (
    BASES, C, F, T, U, VALUES, VERDICTS, Section101Model, check_proof, expected_verdict,
    model_for, section101_rules, v_and)
from bns_fol.semantics.model import format_atom, parse_literal


def section101_scenarios(scenarios=None):
    """Scenarios whose question is decided by Section 101 rules (default: the main benchmark).
    (A Section 103 punishment question, such as SCEN-BNS-025, is outside the checker's scope.)"""
    s101 = {parse_literal(r.conclusion)[1] for r in section101_rules()}
    return [s for s in (scenarios if scenarios is not None else get_benchmark_scenarios())
            if 101 in s.target_sections and parse_literal(s.proposed_conclusion)[1] in s101]


# --------------------------------------------------------------------------------------
# Reference proofs
# --------------------------------------------------------------------------------------
class _ProofBuilder:
    def __init__(self, model: Section101Model):
        self.model = model
        self.steps: List[Dict] = []
        self.id_of: Dict[str, str] = {}

    def _add(self, claim, value, basis, rules=None, uses=None) -> str:
        sid = f"s{len(self.steps) + 1}"
        step = {"id": sid, "claim": claim, "value": value, "basis": basis,
                "rules": rules or [], "uses": uses or []}
        self.steps.append(step)
        self.id_of[claim] = sid
        return sid

    def _premise_atoms(self, rule, binding):
        """Ground premise atoms of a rule; atoms with an unbound variable are skipped."""
        out = []
        for p in rule.premises:
            atom = self.model.ground_with(p.lstrip("~¬"), binding)
            if not any(a in rule.variables for a in parse_literal(atom)[2]):
                out.append(atom)
        return out

    def establish(self, atom: str) -> str:
        if atom in self.id_of:
            return self.id_of[atom]
        m = self.model
        if atom not in m.derived_atoms:
            return self._add(atom, m.fact_value(atom), "FACT")
        rules = m.rules_for[atom]
        if m.defeasible and atom in m.exception_atoms:
            raised = [r for r in rules if m.trigger_value(r, m.value) in (T, C)]
            if not raised:
                uses = [self.establish(m.ground(t)) for r in rules for t in m.triggers(r)]
                return self._add(atom, F, "NOT_RAISED", uses=list(dict.fromkeys(uses)))
            rules = raised          # unraised limbs are FALSE by default and need not be cited
        value = m.value(atom)
        if value == T:
            chosen = [next(r for r in rules if m.rule_value(r, m.value) == T)]
        else:
            chosen = rules
        uses = []
        for r in chosen:
            for prem_atom in self._premise_atoms(r, m.best_binding(r, m.value)):
                uses.append(self.establish(prem_atom))
        return self._add(atom, value, "RULE", rules=[r.rule_id for r in chosen],
                         uses=list(dict.fromkeys(uses)))


def reference_proof(facts: List[str], query: str) -> Dict:
    model = model_for(facts, query)
    b = _ProofBuilder(model)
    _, pred, _ = parse_literal(query)
    if pred == "Murder":
        g = model.ground
        pf = g("PrimaFacieMurder(x, y)")
        b.establish(pf)
        if model.value(pf) != F:
            for atom in sorted(model.exception_atoms):
                b.establish(atom)
            b.establish(g("ExceptedFromMurder(x, y)"))
        b.establish(g("Murder(x, y)"))
        chnam = g("CulpableHomicideNotAmountingToMurder(x, y)")
        if model.value(chnam) == T:
            b.establish(chnam)
    else:
        b.establish(format_atom(*parse_literal(query)[1:]))
    return {"steps": b.steps, "verdict": expected_verdict(facts, query),
            "explanation": "Reference proof generated from ground truth."}


# --------------------------------------------------------------------------------------
# Error injection. Each operator returns (proof, expected_error, expected_step) or None.
# --------------------------------------------------------------------------------------
Mutation = Callable[[Dict, List[str], str], Optional[Tuple[Dict, str, str]]]


def _steps(proof, **match):
    return [s for s in proof["steps"] if all(s.get(k) == v for k, v in match.items())]


def _flip(value):
    return {T: F, F: T}[value]


def m_fact_misstated(proof, facts, query):
    cands = [s for s in _steps(proof, basis="FACT") if s["value"] in (T, F)]
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    s["value"] = _flip(s["value"])
    return p, "FACT_MISSTATED", s["id"]


def m_coherent_wrong_fact(proof, facts, query):
    """A self-consistent proof built from one misread fact: later steps should be PROPAGATED."""
    for i, f in enumerate(facts):
        neg, pred, args = parse_literal(f)
        if pred == "Person":
            continue
        wrong = facts[:i] + [format_atom(pred, args) if neg else "~" + format_atom(pred, args)] + facts[i + 1:]
        p = reference_proof(wrong, query)
        if p["verdict"] == proof["verdict"]:
            continue
        atom = format_atom(pred, args)
        sid = next((s["id"] for s in p["steps"] if s["claim"] == atom), None)
        if sid:
            truly_conflicting = model_for(facts, query).fact_value(atom) == C
            return p, ("CONFLICT_RESOLVED" if truly_conflicting else "FACT_MISSTATED"), sid
    return None


def m_fabricated_fact(proof, facts, query):
    cands = [s for s in _steps(proof, basis="FACT") if s["value"] == U]
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    s["value"] = T
    return p, "FABRICATED_FACT", s["id"]


def m_conflict_resolved(proof, facts, query):
    cands = [s for s in _steps(proof, basis="FACT") if s["value"] == C]
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    s["value"] = T
    return p, "CONFLICT_RESOLVED", s["id"]


def m_conclusion_as_fact(proof, facts, query):
    cands = _steps(proof, basis="RULE")
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    s["basis"], s["rules"] = "FACT", []
    return p, "CONCLUSION_AS_FACT", s["id"]


def m_unknown_rule(proof, facts, query):
    cands = _steps(proof, basis="RULE")
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    s["rules"] = ["RULE-BNS-101-CL-Z"]
    return p, "UNKNOWN_RULE", s["id"]


def m_wrong_rule(proof, facts, query):
    cands = _steps(proof, basis="RULE")
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    s["rules"] = ["RULE-BNS-101-FINAL"] if not s["claim"].startswith("Murder(") else ["RULE-BNS-101-CL-A"]
    return p, "WRONG_RULE", s["id"]


def _exception_rule_step_defeated(proof, model, proviso: bool):
    """Find an exception step that is FALSE because of a proviso (or of an ordinary premise)."""
    for s in _steps(proof, basis="RULE", value=F):
        if s["claim"] not in model.exception_atoms and proviso:
            continue
        for rid in s["rules"]:
            rule = model.rules_by_id[rid]
            b = model.best_binding(rule, model.value)
            vals = [(lit, model.literal_value(lit, model.value, b)) for lit in rule.premises]
            false_lits = [lit for lit, v in vals if v == F]
            others_ok = all(v in (T, U) for lit, v in vals if lit not in false_lits)
            if not false_lits or not others_ok:
                continue
            all_provisos = all(model.is_proviso(lit) for lit in false_lits)
            no_provisos = not any(model.is_proviso(lit) for lit in false_lits)
            if (proviso and all_provisos) or (not proviso and no_provisos):
                return s, rid
    return None


def m_missed_proviso(proof, facts, query):
    model = model_for(facts, query)
    found = _exception_rule_step_defeated(proof, model, proviso=True)
    if not found:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=found[0]["id"])[0]
    s["value"], s["rules"] = T, [found[1]]
    return p, "MISSED_PROVISO", s["id"]


def m_rule_not_applicable(proof, facts, query):
    model = model_for(facts, query)
    found = _exception_rule_step_defeated(proof, model, proviso=False)
    if not found:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=found[0]["id"])[0]
    s["value"], s["rules"] = T, [found[1]]
    return p, "RULE_NOT_APPLICABLE", s["id"]


def m_unsupported_jump(proof, facts, query):
    cands = _steps(proof, basis="RULE", value=U)
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    s["value"] = T
    return p, "UNSUPPORTED_JUMP", s["id"]


def m_wrong_logic_value(proof, facts, query):
    cands = _steps(proof, basis="RULE", value=T)
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    s["value"] = U
    return p, "WRONG_LOGIC_VALUE", s["id"]


def m_incomplete_case_analysis(proof, facts, query):
    """Drop a rule that has to be ruled out (not one for an exception nobody raised)."""
    model = model_for(facts, query)
    raised = set(model.raised_exceptions()) if model.defeasible else set()

    def needed(rule_id):
        rule = model.rules_by_id[rule_id]
        if model.defeasible and rule.rule_type == "EXCEPTION_OVERRIDE":
            return model.ground(rule.premises[0]) in raised
        return True

    for cand in [s for s in _steps(proof, basis="RULE", value=F) if len(s["rules"]) > 1]:
        must = [r for r in cand["rules"] if needed(r)]
        if not must:
            continue
        keep = [r for r in cand["rules"] if r != must[0]][:1]
        if not keep:
            continue
        p = copy.deepcopy(proof)
        s = _steps(p, id=cand["id"])[0]
        s["rules"] = keep
        return p, "INCOMPLETE_CASE_ANALYSIS", s["id"]
    return None


def m_ignored_defence(proof, facts, query):
    model = model_for(facts, query)
    if not model.defeasible:
        return None
    cands = [s for s in _steps(proof, basis="RULE") if s["claim"] in model.exception_atoms]
    if not cands:
        return None
    p = copy.deepcopy(proof)
    s = _steps(p, id=cands[0]["id"])[0]
    # FALSE for the wrong reason / a CONFLICT hidden / a defence that might hold, ignored.
    label = {F: "WRONG_BASIS", C: "CONFLICT_IGNORED"}.get(s["value"], "IGNORED_DEFENCE")
    s["basis"], s["value"], s["rules"] = "NOT_RAISED", F, []
    return p, label, s["id"]


def m_omitted_exception(proof, facts, query):
    model = model_for(facts, query)
    raised = set(model.raised_exceptions()) if model.defeasible else set()
    cands = [s for s in proof["steps"] if s["claim"] in raised]
    if not cands:
        return None
    p = copy.deepcopy(proof)
    gone = cands[0]["id"]
    p["steps"] = [s for s in p["steps"] if s["id"] != gone]
    for s in p["steps"]:
        s["uses"] = [u for u in s["uses"] if u != gone]
    return p, "OMITTED_EXCEPTION", "end"


def m_bad_reference(proof, facts, query):
    p = copy.deepcopy(proof)
    s = p["steps"][-1]
    s["uses"] = s["uses"] + ["s999"]
    return p, "BAD_REFERENCE", s["id"]


def m_verdict_does_not_follow(proof, facts, query):
    p = copy.deepcopy(proof)
    p["verdict"] = next(v for v in VERDICTS if v != proof["verdict"] and v != "CONFLICTING")
    return p, "VERDICT_DOES_NOT_FOLLOW", "verdict"


MUTATIONS: Dict[str, Mutation] = {
    "fact_misstated": m_fact_misstated,
    "coherent_wrong_fact": m_coherent_wrong_fact,
    "fabricated_fact": m_fabricated_fact,
    "conflict_resolved": m_conflict_resolved,
    "conclusion_as_fact": m_conclusion_as_fact,
    "unknown_rule": m_unknown_rule,
    "wrong_rule": m_wrong_rule,
    "missed_proviso": m_missed_proviso,
    "rule_not_applicable": m_rule_not_applicable,
    "unsupported_jump": m_unsupported_jump,
    "wrong_logic_value": m_wrong_logic_value,
    "incomplete_case_analysis": m_incomplete_case_analysis,
    "ignored_defence": m_ignored_defence,
    "omitted_exception": m_omitted_exception,
    "bad_reference": m_bad_reference,
    "verdict_does_not_follow": m_verdict_does_not_follow,
}


def run_mutation_suite(scenarios=None) -> Dict:
    """Insert each error into each applicable reference proof and check that it is found."""
    scenarios = scenarios or section101_scenarios()
    references, cases = [], []
    for sc in scenarios:
        ref = reference_proof(sc.facts, sc.proposed_conclusion)
        res = check_proof(sc.facts, sc.proposed_conclusion, ref, sc.scenario_id)
        references.append({"scenario_id": sc.scenario_id, "steps": len(ref["steps"]),
                           "verdict": ref["verdict"], "accepted": res.proof_valid,
                           "errors": res.root_errors})
        for name, op in MUTATIONS.items():
            out = op(ref, sc.facts, sc.proposed_conclusion)
            if out is None:
                continue
            proof, want_error, want_step = out
            got = check_proof(sc.facts, sc.proposed_conclusion, proof, sc.scenario_id)
            first = got.first_error or {}
            cases.append({
                "scenario_id": sc.scenario_id, "mutation": name,
                "expected_error": want_error, "expected_step": want_step,
                "found_error": first.get("error"), "found_step": first.get("step_id"),
                "detected": not got.proof_valid,
                "correct_label": first.get("error") == want_error and first.get("step_id") == want_step,
                "propagated_steps": got.propagated_steps,
                "verdict_correct": got.verdict_correct,
            })
    by_mutation: Dict[str, Dict] = {}
    for c in cases:
        row = by_mutation.setdefault(c["mutation"], {"cases": 0, "detected": 0, "correct_label": 0})
        row["cases"] += 1
        row["detected"] += c["detected"]
        row["correct_label"] += c["correct_label"]
    return {
        "note": "Errors are inserted by code into correct reference proofs. This measures the "
                "checker, not any LLM.",
        "reference_proofs": references,
        "reference_proofs_accepted": sum(r["accepted"] for r in references),
        "mutation_cases": len(cases),
        "detected": sum(c["detected"] for c in cases),
        "correct_label_and_step": sum(c["correct_label"] for c in cases),
        "by_mutation": by_mutation,
        "cases": cases,
    }


# --------------------------------------------------------------------------------------
# Prompt for the LLM
# --------------------------------------------------------------------------------------
PROMPT_VERSION = "section101-proof-v1"


def rules_text() -> str:
    lines = []
    for r in section101_rules():
        premises = " AND ".join(p.replace("~", "NOT ") for p in r.premises)
        line = f"{r.rule_id}: IF {premises} THEN {r.conclusion}"
        if r.rule_type == "EXCEPTION_DEFENCE":
            trig = r.trigger_premises or [next(p for p in r.premises if not p.startswith("~"))]
            line += f"   [trigger: {', '.join(trig)}]"
        lines.append(line)
    return "\n".join(lines)


INSTRUCTIONS = """You are checking a criminal-law question using ONLY the rules and facts given.
Write a step-by-step proof. Do not use outside legal knowledge and do not invent facts.

TRUTH VALUES: TRUE, FALSE, UNKNOWN, CONFLICT.
- A fact listed below is TRUE. A fact listed with ~ is FALSE. A fact listed both ways is CONFLICT.
- Any other fact is UNKNOWN (never assume it is FALSE).
- AND: FALSE if any part is FALSE; else CONFLICT if any is CONFLICT; else UNKNOWN if any is UNKNOWN; else TRUE.
- OR: TRUE if any part is TRUE; else CONFLICT if any is CONFLICT; else UNKNOWN if any is UNKNOWN; else FALSE.
- NOT: swaps TRUE and FALSE; UNKNOWN and CONFLICT stay the same.
- A conclusion is FALSE only when EVERY rule that could conclude it fails (cite all of them).
- Raised defences (only when the question is Murder): an exception is examined only if the
  trigger fact of one of its rules is TRUE (an exception can have more than one rule). If the trigger is not TRUE, the exception is not raised and counts as
  FALSE: write it with basis NOT_RAISED. If the question is an exception itself, evaluate its
  rule directly.

RULES (x = accused, y = victim, z = any other person named in the facts; substitute the actual names):
{rules}

VERDICT for a Murder question: CONFLICTING if any fact is CONFLICT; else SUPPORTED if
Murder is TRUE; MITIGATED_DEFENCE_APPLIED if CulpableHomicideNotAmountingToMurder is TRUE;
CONTRADICTED if PrimaFacieMurder is FALSE; otherwise INSUFFICIENT_INFORMATION.
For any other question: TRUE -> SUPPORTED, FALSE -> CONTRADICTED, UNKNOWN ->
INSUFFICIENT_INFORMATION, CONFLICT -> CONFLICTING.

OUTPUT: one JSON object:
{{"steps": [ {{"id": "s1", "claim": "<ground atom, no ~>", "value": "TRUE|FALSE|UNKNOWN|CONFLICT",
              "basis": "FACT|RULE|NOT_RAISED", "rules": ["<rule ids used, for RULE steps>"],
              "uses": ["<ids of earlier steps this step relies on>"]}} , ... ],
 "verdict": "SUPPORTED|MITIGATED_DEFENCE_APPLIED|INSUFFICIENT_INFORMATION|CONTRADICTED|CONFLICTING",
 "explanation": "<one or two sentences>"}}
Write facts as FACT steps before the steps that use them. To say something is false, use
value FALSE (never put ~ in a claim). For a Murder question, establish PrimaFacieMurder, every
exception (RULE or NOT_RAISED), ExceptedFromMurder, Murder, and, if it holds,
CulpableHomicideNotAmountingToMurder.

FORMAT EXAMPLE (different people, P and Q; not a complete proof):
{{"steps": [
  {{"id": "s1", "claim": "CausesDeath(P, Q)", "value": "TRUE", "basis": "FACT", "rules": [], "uses": []}},
  {{"id": "s2", "claim": "IntentionToCauseDeath(P, Q)", "value": "TRUE", "basis": "FACT", "rules": [], "uses": []}},
  {{"id": "s3", "claim": "PrimaFacieMurder(P, Q)", "value": "TRUE", "basis": "RULE",
    "rules": ["RULE-BNS-101-CL-A"], "uses": ["s1", "s2"]}},
  {{"id": "s4", "claim": "GraveAndSuddenProvocation(Q, P)", "value": "UNKNOWN", "basis": "FACT", "rules": [], "uses": []}},
  {{"id": "s5", "claim": "Exception1GraveSuddenProvocation(P, Q)", "value": "FALSE", "basis": "NOT_RAISED",
    "rules": [], "uses": ["s4"]}}
 ], "verdict": "...", "explanation": "..."}}
"""


# v2 (used by run_all_experiments.py and demo.py) adds one paragraph. In the v1 runs, o3 and
# gpt-oss-120b wrote separate "NOT X" steps with no rule; the values were right, but v1 never said
# how such a step should be written, so the checker had to flag them as malformed.
PROMPT_VERSION_V2 = "section101-proof-v2"
NEGATION_NOTE = """
NEGATED PREMISES: a premise written NOT X in a rule is not a separate step. Write a step for X
itself (with its own value) and let the rule step use it; the rule applies NOT to that value.
Never write a claim that starts with NOT or ~.
"""


def build_messages(scenario, facts=None, version: str = PROMPT_VERSION) -> List[Dict]:
    """`facts` overrides the scenario's facts (the demo passes the facts the user confirmed)."""
    facts = "\n".join(f"- {f}" for f in (scenario.facts if facts is None else facts))
    user = (f"FACTS:\n{facts}\n\nQUESTION: Does {scenario.proposed_conclusion} hold?\n"
            f"Write the proof as JSON.")
    system = INSTRUCTIONS.format(rules=rules_text())
    if version == PROMPT_VERSION_V2:
        system += NEGATION_NOTE
    elif version != PROMPT_VERSION:
        raise ValueError(f"unknown proof prompt version {version}")
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def response_format(provider: str, model: str) -> Dict:
    if provider != "groq" or model not in ("openai/gpt-oss-20b", "openai/gpt-oss-120b"):
        return {"type": "json_object"}

    def obj(props):
        return {"type": "object", "properties": props, "required": list(props),
                "additionalProperties": False}
    step = obj({"id": {"type": "string"}, "claim": {"type": "string"},
                "value": {"type": "string", "enum": list(VALUES)},
                "basis": {"type": "string", "enum": list(BASES)},
                "rules": {"type": "array", "items": {"type": "string"}},
                "uses": {"type": "array", "items": {"type": "string"}}})
    schema = obj({"steps": {"type": "array", "items": step},
                  "verdict": {"type": "string", "enum": list(VERDICTS)},
                  "explanation": {"type": "string"}})
    return {"type": "json_schema",
            "json_schema": {"name": "section101_proof", "strict": True, "schema": schema}}
