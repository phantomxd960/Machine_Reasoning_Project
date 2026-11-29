"""
Step-by-step checker for LLM-written Section 101 proofs.

The LLM receives the scenario facts and the Section 101 rules, and writes a proof:
a numbered list of steps, each claiming a truth value for one ground atom, plus a
final verdict. This module checks every step and labels the FIRST wrong step with
an error type. It never trusts the LLM's claims: each step is checked twice.

  local check   Does the claim follow from the facts and from the LLM's OWN earlier
                claims, using the rule it cites?  (Is the inference step valid?)
  global check  Is the claim actually true for this scenario?  (Ground truth.)

A step that is locally valid but globally false inherited an earlier mistake and is
labelled PROPAGATED. Only locally invalid steps are root errors.

Truth values
------------
TRUE, FALSE, UNKNOWN (not stated: open world) and CONFLICT (stated both ways).
AND: FALSE if any FALSE, else CONFLICT if any CONFLICT, else UNKNOWN if any UNKNOWN,
     else TRUE.
OR:  TRUE if any TRUE, else CONFLICT if any CONFLICT, else UNKNOWN if any UNKNOWN,
     else FALSE.
NOT: swaps TRUE and FALSE; UNKNOWN and CONFLICT stay.
Without CONFLICT this is exactly the engine's three-valued Kleene logic. The CONFLICT
precedence is the same draft policy as the Exception 5 pilot.

Two modelling assumptions copied from the main engine (bns_verifier/engine.py):
  * Rule completion: the Section 101 rules are the only ways to derive an atom, so an
    atom is FALSE when every rule for it fails.
  * Raised defences: an exception is examined only when its trigger fact is TRUE.
    An exception that is not raised counts as FALSE (the accused's evidential burden).
    This applies when the question is Murder(x, y). When the question is the exception
    itself (e.g. Exception5Consent(A, Z)) the rule is evaluated directly.

The checker's own ground truth is cross-checked against the engine's verdicts in
tests/test_llm_proof_checker.py.
"""
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple

from bns_fol.ontology.signatures import PREDICATE_REGISTRY
from bns_fol.rules.pilot_rules import get_pilot_rules
from bns_fol.rules.schema import StatutoryRule
from bns_fol.semantics.model import format_atom, parse_literal

T, F, U, C = "TRUE", "FALSE", "UNKNOWN", "CONFLICT"
VALUES = (T, F, U, C)
BASES = ("FACT", "RULE", "NOT_RAISED")

VERDICTS = ("SUPPORTED", "MITIGATED_DEFENCE_APPLIED", "INSUFFICIENT_INFORMATION",
            "CONTRADICTED", "CONFLICTING")

# --------------------------------------------------------------------------------------
# Error taxonomy. Each label says what kind of reasoning mistake the step made.
# --------------------------------------------------------------------------------------
ERROR_TYPES = {
    # Reading the facts
    "FABRICATED_FACT": "Asserts TRUE/FALSE for a fact the scenario never states.",
    "FACT_MISSTATED": "Gives a stated fact the wrong value (e.g. flips its polarity).",
    "CONFLICT_RESOLVED": "A fact is stated both ways, but the step picks one side.",
    "CONCLUSION_AS_FACT": "Treats a legal conclusion (e.g. PrimaFacieMurder) as a given fact.",
    # Using rules
    "UNKNOWN_RULE": "Cites a rule id that does not exist in Section 101.",
    "WRONG_RULE": "Cites a rule that cannot conclude this claim.",
    "RULE_NOT_APPLICABLE": "Concludes TRUE from a rule although one of its premises is FALSE.",
    "MISSED_PROVISO": "Grants an exception although one of its provisos holds and defeats it.",
    "UNSUPPORTED_JUMP": "Treats an UNKNOWN premise as known (concludes TRUE or FALSE from missing information).",
    "CONFLICT_IGNORED": "A premise is CONFLICT, but the step concludes TRUE or FALSE anyway.",
    "INCOMPLETE_CASE_ANALYSIS": "Concludes FALSE without ruling out every rule that could derive the claim.",
    "WRONG_LOGIC_VALUE": "Cited rules and premises are fine, but the truth value is computed wrongly.",
    "IGNORED_DEFENCE": "Says an exception was not raised although its trigger fact is TRUE, and it does not fail on its conditions.",
    "WRONG_BASIS": "Right value, wrong justification: calls a defence 'not raised' when it was raised and fails on a condition or proviso.",
    # Proof structure
    "MALFORMED_STEP": "The step is not in the required format.",
    "BAD_REFERENCE": "Refers to a step that does not exist or comes later.",
    "OMITTED_EXCEPTION": "Never addresses an exception whose trigger fact is TRUE.",
    "OMITTED_STEP": "Never establishes an atom the verdict depends on.",
    "VERDICT_DOES_NOT_FOLLOW": "The verdict does not match what the proof's own steps conclude.",
    "WRONG_VERDICT": "Verdict is wrong although no individual step was found wrong.",
    # Not a root error
    "PROPAGATED": "Valid inference from an earlier wrong step; the error is inherited.",
}
ROOT_ERRORS = [k for k in ERROR_TYPES if k != "PROPAGATED"]

# Error groups, so format slips are not counted as reasoning mistakes.
ERROR_GROUPS = {
    "MALFORMED_STEP": "FORMAT", "BAD_REFERENCE": "FORMAT",
    "WRONG_BASIS": "JUSTIFICATION",
    "OMITTED_EXCEPTION": "COVERAGE", "OMITTED_STEP": "COVERAGE",
    "VERDICT_DOES_NOT_FOLLOW": "VERDICT", "WRONG_VERDICT": "VERDICT",
    "PROPAGATED": "INHERITED",
}
def error_group(label: str) -> str:
    return ERROR_GROUPS.get(label, "REASONING")


# --------------------------------------------------------------------------------------
# Four-valued operators
# --------------------------------------------------------------------------------------
def v_and(values: List[str]) -> str:
    for v in (F, C, U):
        if v in values:
            return v
    return T


def v_or(values: List[str]) -> str:
    for v in (T, C, U):
        if v in values:
            return v
    return F


def v_not(value: str) -> str:
    return {T: F, F: T}.get(value, value)


# --------------------------------------------------------------------------------------
# Section 101 rule base
# --------------------------------------------------------------------------------------
def section101_rules() -> List[StatutoryRule]:
    return [r for r in get_pilot_rules()
            if r.section_number == 101 and r.formalization_level == "GOLD"]


def _bind(literal: str, binding: Dict[str, str]) -> Tuple[bool, str]:
    """Ground a rule literal: returns (is_negated, ground_atom)."""
    neg, pred, args = parse_literal(literal)
    return neg, format_atom(pred, [binding.get(a, a) for a in args])


def _canonical(atom: str) -> Tuple[bool, str]:
    neg, pred, args = parse_literal(atom)
    return neg, format_atom(pred, args)


class Section101Model:
    """Ground truth for one scenario and one (accused, victim) pair."""

    def __init__(self, facts: List[str], accused: str, victim: str,
                 defeasible: bool = True, rules: Optional[List[StatutoryRule]] = None):
        self.rules = rules or section101_rules()
        self.binding = {"x": accused, "y": victim}
        self.defeasible = defeasible
        self.rules_by_id = {r.rule_id: r for r in self.rules}
        self.rules_for: Dict[str, List[StatutoryRule]] = {}
        for r in self.rules:
            self.rules_for.setdefault(self.ground(r.conclusion), []).append(r)
        self.derived_atoms = set(self.rules_for)
        self.exception_atoms = {self.ground(r.conclusion) for r in self.rules
                                if r.rule_type == "EXCEPTION_DEFENCE"}

        pos, neg = set(), set()
        for f in facts:
            is_neg, atom = _canonical(f)
            (neg if is_neg else pos).add(atom)
        self.stated: Dict[str, str] = {}
        for atom in pos | neg:
            self.stated[atom] = C if (atom in pos and atom in neg) else (T if atom in pos else F)
        self.has_conflict = any(v == C for v in self.stated.values())
        self._cache: Dict[str, str] = {}
        self._bind_cache: Dict[str, List[Dict[str, str]]] = {}

    # -- helpers ----------------------------------------------------------------------
    def ground(self, literal: str) -> str:
        return _bind(literal, self.binding)[1]

    def ground_with(self, literal: str, binding: Dict[str, str]) -> str:
        return _bind(literal, binding)[1]

    def fact_value(self, atom: str) -> str:
        return self.stated.get(atom, U)

    def triggers(self, rule: StatutoryRule) -> List[str]:
        """Trigger literals of an exception rule (not grounded)."""
        if rule.trigger_premises:
            return list(rule.trigger_premises)
        return [next(p for p in rule.premises if not parse_literal(p)[0])]

    def is_proviso(self, literal: str) -> bool:
        neg, pred, _ = parse_literal(literal)
        sig = PREDICATE_REGISTRY.get(pred)
        return neg and sig is not None and sig.category == "PROVISO"

    def bindings(self, rule: StatutoryRule) -> List[Dict[str, str]]:
        """x and y, plus every value of any extra variable (e.g. the provoker z) found in the facts.
        An extra variable no fact can bind stays unbound, so its premises evaluate to UNKNOWN."""
        key = rule.rule_id
        if key in self._bind_cache:
            return self._bind_cache[key]
        base = dict(self.binding)
        extra = [v for v in rule.variables if v not in base]
        options: Dict[str, List[str]] = {}
        for v in extra:
            values = set()
            for prem in rule.premises:
                _, pred, args = parse_literal(prem)
                if v not in args:
                    continue
                for atom in self.stated:
                    _, a_pred, a_args = parse_literal(atom)
                    if a_pred != pred or len(a_args) != len(args):
                        continue
                    trial, ok = {}, True
                    for ra, ga in zip(args, a_args):
                        if ra in base:
                            ok = ok and base[ra] == ga
                        elif ra in rule.variables:
                            ok = ok and trial.setdefault(ra, ga) == ga
                        else:
                            ok = ok and ra == ga
                    if ok and v in trial:
                        values.add(trial[v])
            options[v] = sorted(values) or [v]
        out = [dict(base)]
        for v in extra:
            out = [{**b, v: val} for b in out for val in options[v]]
        self._bind_cache[key] = out
        return out

    # -- ground truth -----------------------------------------------------------------
    def literal_value(self, literal: str, lookup, binding: Optional[Dict[str, str]] = None) -> str:
        neg, atom = _bind(literal, binding or self.binding)
        value = lookup(atom)
        return v_not(value) if neg else value

    def _antecedent_with(self, rule: StatutoryRule, lookup, binding) -> str:
        return v_and([self.literal_value(p, lookup, binding) for p in rule.premises])

    def antecedent(self, rule: StatutoryRule, lookup) -> str:
        """True if some binding satisfies every premise (existential over extra variables)."""
        return v_or([self._antecedent_with(rule, lookup, b) for b in self.bindings(rule)])

    def best_binding(self, rule: StatutoryRule, lookup) -> Dict[str, str]:
        rank = {T: 0, C: 1, U: 2, F: 3}
        return min(self.bindings(rule), key=lambda b: (
            rank[self._antecedent_with(rule, lookup, b)],
            sum(self.literal_value(p, lookup, b) != T for p in rule.premises)))

    def trigger_value(self, rule: StatutoryRule, lookup) -> str:
        return v_or([v_and([self.literal_value(t, lookup, b) for t in self.triggers(rule)])
                     for b in self.bindings(rule)])

    def rule_value(self, rule: StatutoryRule, lookup) -> str:
        """A rule's contribution to its conclusion. An exception rule inside a Murder question
        counts only when it is raised (its trigger is TRUE); otherwise it gives FALSE."""
        if self.defeasible and rule.rule_type == "EXCEPTION_DEFENCE":
            trig = self.trigger_value(rule, lookup)
            if trig == T:
                return self.antecedent(rule, lookup)
            return C if trig == C else F
        return self.antecedent(rule, lookup)

    def value(self, atom: str) -> str:
        """True value of any atom: stated facts, or derived through the rules."""
        if atom in self._cache:
            return self._cache[atom]
        if atom not in self.derived_atoms:
            result = self.fact_value(atom)
        else:
            result = v_or([self.rule_value(r, self.value) for r in self.rules_for[atom]])
        self._cache[atom] = result
        return result

    def raised_exceptions(self) -> List[str]:
        return [atom for atom in sorted(self.exception_atoms)
                if any(self.trigger_value(r, self.value) in (T, C) for r in self.rules_for[atom])]


# --------------------------------------------------------------------------------------
# Verdicts
# --------------------------------------------------------------------------------------
def _murder_atoms(model: Section101Model) -> Dict[str, str]:
    g = model.ground
    return {"pf": g("PrimaFacieMurder(x, y)"), "exc": g("ExceptedFromMurder(x, y)"),
            "murder": g("Murder(x, y)"), "chnam": g("CulpableHomicideNotAmountingToMurder(x, y)")}


def verdict_from_values(values: Dict[str, str], query: str, model: Section101Model,
                        any_conflict: bool) -> str:
    """Map truth values of the key atoms to one of the engine's verdict labels."""
    if any_conflict:
        return "CONFLICTING"
    _, pred, _ = parse_literal(query)
    if pred == "Murder":
        a = _murder_atoms(model)
        if values.get(a["murder"]) == T:
            return "SUPPORTED"
        if values.get(a["chnam"]) == T:
            return "MITIGATED_DEFENCE_APPLIED"
        if values.get(a["pf"]) == F:
            return "CONTRADICTED"
        return "INSUFFICIENT_INFORMATION"
    v = values.get(_canonical(query)[1], U)
    return {T: "SUPPORTED", F: "CONTRADICTED", C: "CONFLICTING"}.get(v, "INSUFFICIENT_INFORMATION")


def model_for(facts: List[str], query: str) -> Section101Model:
    _, pred, args = parse_literal(query)
    return Section101Model(facts, args[0], args[1], defeasible=(pred == "Murder"))


def expected_verdict(facts: List[str], query: str) -> str:
    model = model_for(facts, query)
    atoms = list(model.derived_atoms) + list(model.stated)
    values = {a: model.value(a) for a in atoms}
    return verdict_from_values(values, query, model, model.has_conflict)


def required_atoms(model: Section101Model, query: str) -> List[str]:
    """Atoms a complete proof must establish."""
    _, pred, _ = parse_literal(query)
    if pred != "Murder":
        return [_canonical(query)[1]]
    a = _murder_atoms(model)
    pf = model.value(a["pf"])
    needed = [a["pf"]]
    if pf in (T, U, C):
        needed += model.raised_exceptions() + [a["exc"]]
    needed.append(a["murder"])
    if model.value(a["chnam"]) == T:
        needed.append(a["chnam"])
    return needed


# --------------------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------------------
@dataclass
class StepResult:
    step_id: str
    claim: str
    claimed: str
    true_value: Optional[str]
    locally_valid: bool
    error: Optional[str] = None
    detail: str = ""
    notes: List[str] = field(default_factory=list)


@dataclass
class ProofCheck:
    scenario_id: str
    query: str
    expected_verdict: str
    llm_verdict: Optional[str]
    verdict_correct: bool
    proof_valid: bool
    first_error: Optional[Dict] = None
    root_errors: List[Dict] = field(default_factory=list)
    propagated_steps: List[str] = field(default_factory=list)
    steps: List[StepResult] = field(default_factory=list)
    proof_errors: List[Dict] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return asdict(self)


# --------------------------------------------------------------------------------------
# The checker
# --------------------------------------------------------------------------------------
class ProofChecker:
    def __init__(self, facts: List[str], query: str, scenario_id: str = ""):
        self.facts = facts
        self.query = format_atom(*parse_literal(query)[1:])
        self.scenario_id = scenario_id
        self.model = model_for(facts, self.query)

    # ---- entry point ----------------------------------------------------------------
    def check(self, proof: Dict) -> ProofCheck:
        steps = proof.get("steps") if isinstance(proof, dict) else None
        results: List[StepResult] = []
        claims: Dict[str, str] = {}            # atom -> value claimed by the LLM so far
        step_ids: Dict[str, int] = {}
        erroneous: set = set()                 # step ids that are wrong (root or propagated)

        if not isinstance(steps, list):
            steps = []
            results.append(StepResult("-", "-", "-", None, False, "MALFORMED_STEP",
                                      "Proof has no list of steps."))

        for index, raw in enumerate(steps):
            res = self._check_step(raw, index, claims, step_ids, erroneous)
            results.append(res)
            if res.error:
                erroneous.add(res.step_id)
            if res.error not in ("MALFORMED_STEP",) and res.claim and res.claimed in VALUES:
                claims[res.claim] = res.claimed
            step_ids.setdefault(res.step_id, index)

        proof_errors = self._check_coverage(claims)
        verdict = proof.get("verdict") if isinstance(proof, dict) else None
        verdict = verdict.strip().upper() if isinstance(verdict, str) else verdict
        expected = expected_verdict(self.facts, self.query)
        own = verdict_from_values(claims, self.query, self.model,
                                  any(v == C for v in claims.values()))
        step_root = [r for r in results if r.error and r.error != "PROPAGATED"]
        if verdict not in VERDICTS:
            proof_errors.append({"error": "MALFORMED_STEP", "step_id": "verdict",
                                 "detail": f"Verdict {verdict!r} is not one of {VERDICTS}."})
        elif verdict != own:
            proof_errors.append({"error": "VERDICT_DOES_NOT_FOLLOW", "step_id": "verdict",
                                 "detail": f"Steps imply {own}, but the verdict says {verdict}."})
        elif verdict != expected and not step_root and not proof_errors:
            proof_errors.append({"error": "WRONG_VERDICT", "step_id": "verdict",
                                 "detail": f"Expected {expected}."})

        roots = [{"step_id": r.step_id, "error": r.error, "detail": r.detail} for r in step_root]
        roots += proof_errors
        return ProofCheck(
            scenario_id=self.scenario_id, query=self.query, expected_verdict=expected,
            llm_verdict=verdict, verdict_correct=(verdict == expected),
            proof_valid=(not roots and verdict == expected),
            first_error=roots[0] if roots else None, root_errors=roots,
            propagated_steps=[r.step_id for r in results if r.error == "PROPAGATED"],
            steps=results, proof_errors=proof_errors)

    # ---- one step -------------------------------------------------------------------
    def _check_step(self, raw, index, claims, step_ids, erroneous) -> StepResult:
        if not isinstance(raw, dict):
            return StepResult(f"#{index + 1}", "", "", None, False, "MALFORMED_STEP", "Step is not an object.")
        sid = str(raw.get("id", f"#{index + 1}"))
        claim_text, claimed, basis = raw.get("claim"), raw.get("value"), raw.get("basis")
        claimed = claimed.strip().upper() if isinstance(claimed, str) else claimed   # "True" -> "TRUE"
        basis = basis.strip().upper() if isinstance(basis, str) else basis
        uses = raw.get("uses", []) or []

        def bad(error, detail, claim="", true_value=None):
            return StepResult(sid, claim, str(claimed), true_value, False, error, detail)

        if sid in step_ids:
            return bad("MALFORMED_STEP", f"Step id {sid} is used twice.")
        if not isinstance(claim_text, str) or "(" not in claim_text:
            return bad("MALFORMED_STEP", "Claim must be a ground atom such as CausesDeath(A, B).")
        neg, claim = _canonical(claim_text)
        if claimed not in VALUES:
            return bad("MALFORMED_STEP", f"Value must be one of {VALUES}.", claim)
        negation_note = None
        if neg:
            # "~P = FALSE" means P = TRUE. Judge what the step actually claims, not its spelling.
            claimed = v_not(claimed)
            negation_note = f"Negated claim {claim_text!r} read as {claim} = {claimed}."
        if basis not in BASES:
            return bad("MALFORMED_STEP", f"Basis must be one of {BASES}.", claim)
        if not isinstance(uses, list) or any(str(u) not in step_ids for u in uses):
            missing = [u for u in (uses if isinstance(uses, list) else [uses]) if str(u) not in step_ids]
            return bad("BAD_REFERENCE", f"Uses unknown or later step(s): {missing}.", claim,
                       self.model.value(claim))

        truth = self.model.value(claim)
        depends_on_error = bool(erroneous)     # some earlier step is already wrong

        if basis == "FACT":
            error, detail = self._check_fact(claim, claimed)
        elif basis == "RULE":
            error, detail = self._check_rule(claim, claimed, raw.get("rules"), claims)
        else:
            error, detail = self._check_not_raised(claim, claimed, claims)

        res = StepResult(sid, claim, claimed, truth, error is None, error, detail)
        if error is None and claimed != truth:
            if depends_on_error:
                res.error = "PROPAGATED"
                res.detail = (f"Follows from earlier claims, but the true value is {truth}; "
                              f"the mistake is inherited.")
            else:
                res.error, res.detail = "WRONG_LOGIC_VALUE", f"True value is {truth}."
        if error is not None and claimed == truth:
            res.notes.append("The claimed value happens to be true, but the justification is invalid.")
        if negation_note:
            res.notes.append(negation_note)
        return res

    def _check_fact(self, atom: str, claimed: str) -> Tuple[Optional[str], str]:
        if atom in self.model.derived_atoms:
            return "CONCLUSION_AS_FACT", f"{atom} is a conclusion of Section 101 rules, not a given fact."
        given = self.model.fact_value(atom)
        if claimed == given:
            return None, ""
        if given == C:
            return "CONFLICT_RESOLVED", f"{atom} is stated both TRUE and FALSE; the step says {claimed}."
        if given == U and claimed in (T, F):
            return "FABRICATED_FACT", f"{atom} is not stated in the scenario."
        return "FACT_MISSTATED", f"The scenario gives {atom} = {given}, the step says {claimed}."

    def _local(self, claims: Dict[str, str]):
        """Lookup that prefers the LLM's own earlier claims, then the stated facts."""
        def lookup(atom: str) -> str:
            if atom in claims:
                return claims[atom]
            if atom in self.model.derived_atoms:
                return self.model.value(atom)   # premise never shown: fall back to truth
            return self.model.fact_value(atom)
        return lookup

    def _check_rule(self, atom, claimed, rule_ids, claims) -> Tuple[Optional[str], str]:
        if not isinstance(rule_ids, list) or not rule_ids:
            return "MALFORMED_STEP", "A RULE step must list the rule id(s) it uses in 'rules'."
        unknown = [r for r in rule_ids if r not in self.model.rules_by_id]
        if unknown:
            return "UNKNOWN_RULE", f"No Section 101 rule called {unknown}."
        wrong = [r for r in rule_ids if self.model.ground(self.model.rules_by_id[r].conclusion) != atom]
        if wrong:
            return "WRONG_RULE", f"{wrong} cannot conclude {atom}."
        lookup = self._local(claims)
        cited = [self.model.rules_by_id[r] for r in rule_ids]
        all_rules = self.model.rules_for[atom]
        uncited = [r for r in all_rules if r.rule_id not in rule_ids]
        # An exception rule that is not raised is FALSE by default: it need not be cited.
        auto_false = [r for r in uncited if self._unraised(r, lookup)]
        complete = len(uncited) == len(auto_false)
        values = [self.model.rule_value(r, lookup) for r in cited]
        if complete:
            derived = v_or(values + [F] * len(auto_false))
        elif T in values:
            derived = T
        elif C in values:
            derived = C
        else:
            derived = U if U in values else "OPEN"   # OPEN: cited rules fail, others unexamined
        not_raised = (self.model.defeasible and atom in self.model.exception_atoms
                      and all(self.model.trigger_value(r, lookup) not in (T, C) for r in all_rules))
        if claimed == U and derived == F and not_raised:
            return "WRONG_LOGIC_VALUE", ("The defence is not raised (its trigger is not TRUE), "
                                         "so it counts as FALSE.")

        if claimed == derived:
            return None, ""
        if claimed == T:
            return self._explain_true(cited, lookup)
        if claimed == F:
            if derived == "OPEN":
                missing = sorted(r.rule_id for r in uncited if r not in auto_false)
                return "INCOMPLETE_CASE_ANALYSIS", f"Other rules for {atom} were not ruled out: {missing}."
            if derived == U:
                return "UNSUPPORTED_JUMP", f"A premise is UNKNOWN, so {atom} cannot be concluded FALSE."
            if derived == C:
                return "CONFLICT_IGNORED", "A premise is CONFLICT."
            return "WRONG_LOGIC_VALUE", f"The cited rule(s) give {derived}."
        if claimed == U and derived == "OPEN":
            if self.model.value(atom) == U:
                return None, ""
            missing = sorted(r.rule_id for r in uncited if r not in auto_false)
            return "INCOMPLETE_CASE_ANALYSIS", (f"Left UNKNOWN, but checking the other rules "
                                                f"{missing} would decide it.")
        if claimed == C and derived != C:
            return "WRONG_LOGIC_VALUE", f"No premise is CONFLICT; the cited rule(s) give {derived}."
        return "WRONG_LOGIC_VALUE", f"The cited rule(s) give {derived}, not {claimed}."

    def _unraised(self, rule: StatutoryRule, lookup) -> bool:
        """A rule that need not be cited: an exception limb that is not raised, or the rule that
        combines such an exception into ExceptedFromMurder (inside a Murder question)."""
        if not self.model.defeasible:
            return False
        if rule.rule_type == "EXCEPTION_DEFENCE":
            return self.model.trigger_value(rule, lookup) not in (T, C)
        if rule.rule_type == "EXCEPTION_OVERRIDE":
            exc = self.model.ground(rule.premises[0])
            if exc in self.model.exception_atoms:
                return all(self._unraised(r, lookup) for r in self.model.rules_for[exc])
        return False

    def _explain_true(self, cited, lookup) -> Tuple[str, str]:
        """Why a TRUE claim from these rules is wrong: classify by the closest rule."""
        best = None
        for rule in cited:
            for b in self.model.bindings(rule):
                vals = [(p, self.model.literal_value(p, lookup, b)) for p in rule.premises]
                failing = [(p, v) for p, v in vals if v != T]
                if best is None or len(failing) < len(best[1]):
                    best = (rule, failing, b)
        rule, failing, b = best
        provisos = [p for p, v in failing if v == F and self.model.is_proviso(p)]
        others = [(p, v) for p, v in failing if p not in provisos]
        if provisos and not any(v == F for _, v in others):
            atoms = [self.model.ground_with(p.lstrip("~¬"), b) for p in provisos]
            return "MISSED_PROVISO", f"Proviso holds: {atoms}, so {rule.rule_id} is defeated."
        if any(v == F for _, v in failing):
            atoms = [self.model.ground_with(p, b) for p, v in failing if v == F]
            return "RULE_NOT_APPLICABLE", f"{rule.rule_id} needs {atoms}, which are FALSE."
        if any(v == C for _, v in failing):
            return "CONFLICT_IGNORED", f"{rule.rule_id} has a CONFLICT premise."
        atoms = [self.model.ground_with(p, b) for p, v in failing]
        return "UNSUPPORTED_JUMP", f"{rule.rule_id} has UNKNOWN premise(s): {atoms}."

    def _check_not_raised(self, atom, claimed, claims) -> Tuple[Optional[str], str]:
        if atom not in self.model.exception_atoms:
            return "MALFORMED_STEP", "NOT_RAISED applies only to an exception."
        if claimed != F:
            return "MALFORMED_STEP", "A NOT_RAISED step must have value FALSE."
        lookup = self._local(claims)
        for rule in self.model.rules_for[atom]:
            trig = self.model.trigger_value(rule, lookup)
            if trig == C:
                return "CONFLICT_IGNORED", "The trigger fact is CONFLICT."
            if trig == T:
                shown = [self.model.ground(t) for t in self.model.triggers(rule)]
                if self.model.antecedent(rule, lookup) == F:
                    return "WRONG_BASIS", (f"Trigger {shown} of {rule.rule_id} is TRUE, so the defence is raised; "
                                           f"FALSE is right, but because a condition or proviso fails, "
                                           f"not because it was not raised.")
                return "IGNORED_DEFENCE", f"Trigger {shown} of {rule.rule_id} is TRUE, so the defence is raised."
        if not self.model.defeasible:
            return "UNSUPPORTED_JUMP", ("The question is about this exception itself; an absent trigger "
                                        "leaves it UNKNOWN, not FALSE.")
        return None, ""

    # ---- whole-proof checks ---------------------------------------------------------
    def _check_coverage(self, claims: Dict[str, str]) -> List[Dict]:
        errors = []
        for atom in required_atoms(self.model, self.query):
            if atom not in claims:
                kind = "OMITTED_EXCEPTION" if atom in self.model.exception_atoms else "OMITTED_STEP"
                errors.append({"error": kind, "step_id": "end",
                               "detail": f"The proof never establishes {atom}."})
        return errors


def check_proof(facts: List[str], query: str, proof: Dict, scenario_id: str = "") -> ProofCheck:
    return ProofChecker(facts, query, scenario_id).check(proof)
