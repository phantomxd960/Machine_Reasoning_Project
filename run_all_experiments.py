"""
Run EVERY experiment for one model, on the SAME scenarios, with the SAME settings.

    python run_all_experiments.py --provider openai --model gpt-4o-mini
    python run_all_experiments.py --provider openai --model o3-2025-04-16
    python run_all_experiments.py --provider groq   --model openai/gpt-oss-120b

    python run_all_experiments.py --compare          # cross-model report (no API calls)

If a run stops (network, rate limit, Ctrl+C), run the SAME command again: everything already
saved is reused and only the missing calls are made.

Scenarios: the 25 main benchmark scenarios + the 15 hard/misleading ones (HARD-001..015), 40 in all.
Use --scenarios main or --scenarios hard to run only one part, and --limit N for a quick trial.

What is run for each scenario (each part can be chosen with --experiments):

  solver      Solver on the HAND-WRITTEN facts. This is the reference answer (no API calls).
  direct      Exp 1a. The LLM reads the story and gives the verdict itself (no rules given).
  direct_cot  Exp 1a-CoT. The same, but the LLM must reason step by step first and give the verdict
              last (zero-shot chain-of-thought). Answers "would CoT alone fix the mistakes?"
  extraction  Exp 1b. The LLM reads the story and writes facts; the SOLVER gives the verdict.
              Three ways of extracting (--modes): baseline, grounded (every fact must quote the
              story), loop (grounded + the solver asks follow-up questions about missing facts).
  level1      Exp 2. Reading errors: the LLM's facts against the hand-written facts, and which
              errors changed the verdict (computed from the saved extraction; no API calls).
  proofs      Exp 3 (Level 2). The LLM gets the HAND-WRITTEN facts and the rules and writes a
              step-by-step proof; the checker finds the first wrong step. Section 101 questions only.

Everything goes to data/output/experiments/<model>/ . The settings actually used
(temperature, token budget, prompt versions, scenario ids) are saved in run_info.json.
"""
import argparse
import json
import sys
import traceback
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from bns_scenarios.hard_suite import get_all_scenarios, get_hard_scenarios
from bns_scenarios.benchmark_suite import get_benchmark_scenarios
from bns_scenarios.schema import LegalVerdict
from bns_verifier import direct_verdict
from bns_verifier.engine import LegalVerificationEngine
from bns_verifier.fact_error_analysis import analyse_scenario, summarise
from bns_verifier.fact_extractor import MODES, FactExtractor, NeuroSymbolicPipeline, compare_facts
from bns_verifier.llm_client import PROVIDERS, LLMClient, LLMUnavailable, model_slug
from bns_verifier.llm_proof_checker import check_proof, error_group
from bns_verifier.proof_experiment import (
    PROMPT_VERSION_V2, build_messages, response_format, section101_scenarios)

OUT_ROOT = Path("data/output/experiments")
EXPERIMENTS = ("solver", "direct", "direct_cot", "extraction", "level1", "proofs")
SUPPORTED = LegalVerdict.SUPPORTED.value


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------
def load(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(path: Path, obj):
    """Write atomically, so an interrupted run never leaves a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    tmp.replace(path)


def subset_of(sid: str) -> str:
    return "hard" if sid.startswith("HARD") else "main"


def pick_scenarios(which: str, limit=None):
    scenarios = {"all": get_all_scenarios, "main": get_benchmark_scenarios, "hard": get_hard_scenarios}[which]()
    return scenarios[:limit] if limit else scenarios


LLM_EXPERIMENTS = ("direct", "direct_cot", "extraction", "proofs")
RESULT_FILES = {"direct": "direct.json", "direct_cot": "direct_cot.json",
                "extraction": "extraction.json", "proofs": "proofs.json"}


def check_settings(info_path: Path, settings: dict, experiments=(), add_to: bool = False):
    """A resumed run must use the same prompts and settings, or the results would be mixed.

    With add_to=True a NEW experiment may be added to an existing model folder from a different
    host (e.g. gpt-4o-mini through GitHub Models after the OpenAI credit ran out). Its own
    provider/model/token budget is then recorded under "experiment_settings" and shown in the report.
    """
    saved = load(info_path, None)
    host = {k: settings.get(k) for k in ("provider", "model", "max_completion_tokens")}
    llm_exps = [e for e in experiments if e in LLM_EXPERIMENTS]
    if saved is None:
        settings["experiment_settings"] = {e: host for e in llm_exps}
        save(info_path, settings)
        return
    per_exp = saved.setdefault("experiment_settings", {})
    base = {k: saved.get(k) for k in ("provider", "model", "max_completion_tokens")}
    for e in llm_exps:
        before = per_exp.get(e)
        if before is None and (info_path.parent / RESULT_FILES[e]).exists():
            before = base                      # run before per-experiment settings were recorded
        if before is not None:
            # Compare only what defines the run; the recorded temperature is information, not a setting.
            before = {k: before.get(k) for k in ("provider", "model", "max_completion_tokens")}
            if before != host:
                raise SystemExit(f"{e} in {info_path.parent} was run with {before}, not {host}. "
                                 "Use another --output folder.")
        elif host != base and not add_to:
            raise SystemExit(f"{info_path.parent} was made with {base}. To add {e} from {host} to it, "
                             f"use --add-to {info_path.parent} (the report will show which host ran it).")
        per_exp[e] = host
    # A prompt that was already used must not change; a NEW experiment (e.g. direct_cot) may be added.
    old_p, new_p = saved.get("prompt_versions", {}), settings.get("prompt_versions", {})
    changed = [k for k in old_p if k in new_p and old_p[k] != new_p[k]]
    if changed:
        raise SystemExit(f"{info_path} was made with different prompt versions for {changed}. "
                         "Use another --output folder.")
    saved["prompt_versions"] = {**old_p, **new_p}
    saved["scenario_ids"] = sorted(set(saved.get("scenario_ids", [])) | set(settings["scenario_ids"]))
    saved.setdefault("resumed_at", []).append(settings["started_at"])
    save(info_path, saved)


# --------------------------------------------------------------------------------------
# The experiments
# --------------------------------------------------------------------------------------
def run_solver(scenarios, out: Path):
    engine = LegalVerificationEngine()
    records = {}
    for sc in scenarios:
        t = engine.verify_scenario(sc)
        records[sc.scenario_id] = {
            "verdict": t.computed_verdict.value, "gold": sc.ground_truth_verdict.value,
            "correct": t.verdict_matches_ground_truth, "sanctions": t.applicable_sanctions,
            "sanction_matches_expected": t.sanction_matches_expected,
            "explanation": t.final_legal_explanation}
    save(out / "solver.json", {"note": "solver on the hand-written facts (reference)", "records": records})
    print(f"solver: {sum(r['correct'] for r in records.values())}/{len(records)} match the expected verdict")


def run_direct(scenarios, out: Path, llm: LLMClient, cot: bool = False):
    path = out / ("direct_cot.json" if cot else "direct.json")
    version = direct_verdict.DIRECT_COT_PROMPT_VERSION if cot else direct_verdict.DIRECT_PROMPT_VERSION
    data = load(path, {"prompt_version": version, "records": {}})
    for sc in scenarios:
        if sc.scenario_id in data["records"]:
            continue
        print(f"{'direct_cot' if cot else 'direct':10s} {sc.scenario_id}", flush=True)
        rec = direct_verdict.ask(llm, sc, cot=cot)
        rec["gold"] = sc.ground_truth_verdict.value
        rec["correct"] = rec["verdict"] == rec["gold"]
        rec["unsafe_supported"] = rec["verdict"] == SUPPORTED and rec["gold"] != SUPPORTED
        data["records"][sc.scenario_id] = rec
        save(path, data)


def run_extraction(scenarios, out: Path, llm: LLMClient, modes):
    path = out / "extraction.json"
    data = load(path, {"modes": {}})
    extractor = FactExtractor(llm=llm)
    pipeline = NeuroSymbolicPipeline(extractor, LegalVerificationEngine())
    for mode in modes:
        block = data["modes"].setdefault(mode, {"records": {}})
        for sc in scenarios:
            if sc.scenario_id in block["records"]:
                continue
            print(f"extraction {mode:8s} {sc.scenario_id}", flush=True)
            extractor.call_log = []
            res = pipeline.run(sc, mode=mode)
            verdict = res["trace"].computed_verdict.value
            gold = sc.ground_truth_verdict.value
            block["records"][sc.scenario_id] = {
                "extracted": res["facts"], "rejected": res["rejected"], "evidence": res["evidence"],
                **compare_facts(res["facts"], sc.facts),
                "verdict_from_extracted_facts": verdict, "gold": gold, "correct": verdict == gold,
                "unsafe_supported": verdict == SUPPORTED and gold != SUPPORTED,
                "llm_calls": res["llm_calls"], "clarification_rounds": res["clarification_rounds"],
                "calls": extractor.call_log,
            }
            save(path, data)


def run_level1(scenarios, out: Path):
    data = load(out / "extraction.json", None)
    if data is None:
        print("level1: no extraction.json yet; skipped")
        return
    by_id = {s.scenario_id: s for s in scenarios}
    engine = LegalVerificationEngine()
    result = {"modes": {}}
    for mode, block in data["modes"].items():
        rows = [analyse_scenario(by_id[sid], rec["extracted"], engine)
                for sid, rec in block["records"].items() if sid in by_id]
        result["modes"][mode] = {"summary": summarise(rows), "rows": rows}
    save(out / "level1.json", result)
    print("level1: written")


def run_proofs(scenarios, out: Path, llm: LLMClient):
    path = out / "proofs.json"
    data = load(path, {"prompt_version": PROMPT_VERSION_V2, "records": {}})
    fmt = response_format(llm.provider, llm.model)
    for sc in section101_scenarios(scenarios):
        rec = data["records"].get(sc.scenario_id)
        if rec is None:
            print(f"proofs     {sc.scenario_id}", flush=True)
            messages = build_messages(sc, version=PROMPT_VERSION_V2)
            answer, call = llm.chat_json(messages, fmt)
            rec = {"answer": answer, "call": {k: v for k, v in call.items() if k != "content"},
                   "content": call["content"]}
        # Always re-check, so a checker fix applies to saved answers too.
        if rec["answer"] is None:
            rec["check"] = {"status": "INVALID_RESPONSE"}
        else:
            rec["check"] = check_proof(sc.facts, sc.proposed_conclusion, rec["answer"], sc.scenario_id).to_dict()
            rec["check"]["status"] = "CHECKED"
        data["records"][sc.scenario_id] = rec
        save(path, data)


# --------------------------------------------------------------------------------------
# Per-model summary
# --------------------------------------------------------------------------------------
NEGATE = {"TRUE": "FALSE", "FALSE": "TRUE", "UNKNOWN": "UNKNOWN", "CONFLICT": "CONFLICT"}


def proof_class(check: dict, answer: dict) -> str:
    """VALID / FORMAT_ONLY (only correctly-valued 'NOT X' steps written wrongly) / SUBSTANTIVE / INVALID."""
    if check.get("status") != "CHECKED":
        return "INVALID"
    if not check["root_errors"]:
        return "VALID"
    steps = {s.get("id"): s for s in (answer or {}).get("steps", [])}
    truth = {s["claim"].replace(" ", ""): s["true_value"] for s in check["steps"] if s.get("true_value")}
    for err in check["root_errors"]:
        step = steps.get(err.get("step_id")) or {}
        claim = str(step.get("claim", "")).strip()
        inner = truth.get(claim[4:].replace(" ", "")) if claim.startswith("NOT ") else None
        if not (err["error"] in ("MALFORMED_STEP", "UNKNOWN_RULE") and inner and NEGATE[inner] == step.get("value")):
            return "SUBSTANTIVE"
    return "FORMAT_ONLY"


def model_summary(out: Path) -> dict:
    s = {"model_dir": out.name, "run_info": load(out / "run_info.json", {})}
    solver = load(out / "solver.json", {}).get("records", {})
    direct = load(out / "direct.json", {}).get("records", {})
    direct_cot = load(out / "direct_cot.json", {}).get("records", {})
    extraction = load(out / "extraction.json", {}).get("modes", {})
    level1 = load(out / "level1.json", {}).get("modes", {})
    proofs = load(out / "proofs.json", {}).get("records", {})

    def frac(records, key="correct", subset=None):
        rs = [r for sid, r in records.items() if subset in (None, subset_of(sid))]
        return {"n": len(rs), "correct": sum(bool(r.get(key)) for r in rs),
                "unsafe_supported": sum(bool(r.get("unsafe_supported")) for r in rs)}

    for subset in (None, "main", "hard"):
        name = subset or "all"
        block = {"solver": frac(solver, subset=subset), "direct": frac(direct, subset=subset),
                 "direct_cot": frac(direct_cot, subset=subset), "extraction": {}}
        for mode, b in extraction.items():
            rs = {sid: r for sid, r in b["records"].items() if subset in (None, subset_of(sid))}
            f = frac(rs)
            f["mean_f1"] = round(sum(r["f1"] for r in rs.values()) / len(rs), 3) if rs else None
            f["llm_calls"] = sum(r["llm_calls"] for r in rs.values())
            block["extraction"][mode] = f
        for mode, b in level1.items():
            rows = [r for r in b["rows"] if subset in (None, subset_of(r["scenario_id"]))]
            block["extraction"].setdefault(mode, {})["level1"] = summarise(rows) if rows else None
        pr = {sid: r for sid, r in proofs.items() if subset in (None, subset_of(sid))}
        classes = Counter(proof_class(r["check"], r.get("answer")) for r in pr.values())
        checked = [r["check"] for r in pr.values() if r["check"].get("status") == "CHECKED"]
        block["proofs"] = {
            "n": len(pr), "invalid_responses": classes["INVALID"],
            "verdict_correct": sum(c["verdict_correct"] for c in checked),
            "valid_strict": classes["VALID"],
            "valid_ignoring_not_format": classes["VALID"] + classes["FORMAT_ONLY"],
            "substantive_error": classes["SUBSTANTIVE"],
            "right_verdict_substantive_error": sum(
                c["verdict_correct"] and proof_class(c, pr[c["scenario_id"]].get("answer")) == "SUBSTANTIVE"
                for c in checked),
            "first_error_types": dict(Counter(c["first_error"]["error"] for c in checked
                                              if c["first_error"]).most_common()),
            "first_error_groups": dict(Counter(error_group(c["first_error"]["error"]) for c in checked
                                               if c["first_error"]).most_common()),
        }
        s[name] = block
    return s


def per_scenario_rows(out: Path):
    """One row per scenario: what every method concluded."""
    solver = load(out / "solver.json", {}).get("records", {})
    direct = load(out / "direct.json", {}).get("records", {})
    direct_cot = load(out / "direct_cot.json", {}).get("records", {})
    extraction = load(out / "extraction.json", {}).get("modes", {})
    proofs = load(out / "proofs.json", {}).get("records", {})
    rows = []
    for sid, sol in solver.items():
        row = {"scenario_id": sid, "gold": sol["gold"], "solver_on_handwritten_facts": sol["verdict"],
               "direct_llm": direct.get(sid, {}).get("verdict"),
               "direct_llm_cot": direct_cot.get(sid, {}).get("verdict")}
        for mode, b in extraction.items():
            row[f"llm_facts_{mode}"] = b["records"].get(sid, {}).get("verdict_from_extracted_facts")
        p = proofs.get(sid)
        if p:
            c = p["check"]
            row["proof_verdict"] = c.get("llm_verdict")
            row["proof_class"] = proof_class(c, p.get("answer"))
            row["proof_first_error"] = (c.get("first_error") or {}).get("error")
        rows.append(row)
    return rows


def mark(value, gold):
    if value is None:
        return "–"
    return "✓" if value == gold else f"✗ {value}"


def model_report(out: Path) -> str:
    s = model_summary(out)
    info = s["run_info"]
    L = [f"# All experiments: {info.get('model', out.name)}", ""]
    L.append(f"Provider {info.get('provider')}, temperature {info.get('temperature')}, "
             f"max completion tokens {info.get('max_completion_tokens')}, prompts {info.get('prompt_versions')}.")
    for e, h in info.get("experiment_settings", {}).items():
        if (h.get("provider"), h.get("model")) != (info.get("provider"), info.get("model")):
            L.append(f"**Note:** `{e}` was run through {h.get('provider')} as `{h.get('model')}` "
                     f"(max tokens {h.get('max_completion_tokens')}, temperature {h.get('temperature')}).")
    L.append("")
    L.append("| Method | All | Main 25 | Hard 15 |")
    L.append("|---|---|---|---|")

    def cell(b, key="correct"):
        return f"{b[key]}/{b['n']}" if b and b.get("n") else "–"
    L.append("| Solver on hand-written facts (reference) | " +
             " | ".join(cell(s[k]["solver"]) for k in ("all", "main", "hard")) + " |")
    L.append("| LLM answers directly (Exp 1a) | " +
             " | ".join(cell(s[k]["direct"]) for k in ("all", "main", "hard")) + " |")
    L.append("| LLM answers directly with chain-of-thought (Exp 1a-CoT) | " +
             " | ".join(cell(s[k].get("direct_cot")) for k in ("all", "main", "hard")) + " |")
    for mode in s["all"]["extraction"]:
        L.append(f"| LLM facts → solver, {mode} (Exp 1b) | " +
                 " | ".join(cell(s[k]["extraction"].get(mode)) for k in ("all", "main", "hard")) + " |")
    L.append("| LLM proof on hand-written facts: verdict right (Exp 3) | " +
             " | ".join(cell(s[k]["proofs"], "verdict_correct") for k in ("all", "main", "hard")) + " |")
    L.append("| LLM proof: fully valid (strict) | " +
             " | ".join(cell(s[k]["proofs"], "valid_strict") for k in ("all", "main", "hard")) + " |")
    L.append("| LLM proof: valid, ignoring NOT-step format | " +
             " | ".join(cell(s[k]["proofs"], "valid_ignoring_not_format") for k in ("all", "main", "hard")) + " |")
    L.append("")
    L.append("Unsafe = SUPPORTED (guilty) when the expected answer is not SUPPORTED.")
    L.append("")
    L.append("| Method | Unsafe SUPPORTED (all) |")
    L.append("|---|---|")
    u = lambda x: x["unsafe_supported"] if x and x.get("n") else "–"
    L.append(f"| LLM answers directly | {u(s['all']['direct'])} |")
    L.append(f"| LLM answers directly with CoT | {u(s['all']['direct_cot'])} |")
    for mode, b in s["all"]["extraction"].items():
        L.append(f"| LLM facts → solver, {mode} | {u(b)} |")
    L.append("")

    L.append("## Exp 2: reading errors (Level 1)")
    L.append("")
    L.append("| Mode | Mean F1 | Reading errors | Verdict-changing | Right verdict despite errors | Errors cancel out |")
    L.append("|---|---|---|---|---|---|")
    for mode, b in s["all"]["extraction"].items():
        l1 = b.get("level1") or {}
        L.append(f"| {mode} | {b.get('mean_f1')} | {l1.get('reading_errors', '–')} | "
                 f"{l1.get('verdict_changing_errors', '–')} | {l1.get('right_verdict_despite_reading_errors', '–')} | "
                 f"{l1.get('right_verdict_by_cancelling_errors', '–')} |")
    L.append("")
    p = s["all"]["proofs"]
    L.append("## Exp 3: reasoning errors in proofs (Level 2)")
    L.append("")
    L.append(f"{p['n']} Section 101 questions; {p['invalid_responses']} invalid responses; "
             f"{p['right_verdict_substantive_error']} proofs reach the right verdict with a real reasoning error.")
    L.append("")
    L.append(f"First error types: {p['first_error_types'] or 'none'}")
    L.append("")

    L.append("## Every scenario, every method")
    L.append("")
    rows = per_scenario_rows(out)
    modes = list(s["all"]["extraction"])
    L.append("| Scenario | Expected | Solver | Direct LLM | Direct + CoT | " +
             " | ".join(f"Facts→solver {m}" for m in modes) + " | Proof verdict | Proof |")
    L.append("|---|---|---|---|---|" + "---|" * len(modes) + "---|---|")
    for r in rows:
        g = r["gold"]
        proof = r.get("proof_class")
        proof_txt = "–" if proof is None else (proof + (f" ({r['proof_first_error']})" if proof == "SUBSTANTIVE" else ""))
        L.append(f"| {r['scenario_id']} | {g} | {mark(r['solver_on_handwritten_facts'], g)} | "
                 f"{mark(r['direct_llm'], g)} | {mark(r.get('direct_llm_cot'), g)} | " +
                 " | ".join(mark(r.get(f'llm_facts_{m}'), g) for m in modes) +
                 f" | {mark(r.get('proof_verdict'), g)} | {proof_txt} |")
    return "\n".join(L)


# --------------------------------------------------------------------------------------
# Cross-model comparison
# --------------------------------------------------------------------------------------
def model_dirs():
    return sorted(d for d in OUT_ROOT.iterdir() if d.is_dir() and (d / "run_info.json").exists()) \
        if OUT_ROOT.exists() else []


def has_llm_results(d: Path) -> bool:
    """Skip folders left by a run that stopped before any model answered (e.g. a wrong model name)."""
    return any((d / f).exists() for f in RESULT_FILES.values())


def compare_all() -> str:
    dirs = [d for d in model_dirs() if has_llm_results(d)]
    if not dirs:
        return "No runs found in " + str(OUT_ROOT)
    sums = [model_summary(d) for d in dirs]
    L = ["# Cross-model comparison (all experiments, same scenarios and settings)", ""]
    for subset, title in (("all", "All 40 scenarios"), ("main", "Main benchmark (25)"), ("hard", "Hard / misleading set (15)")):
        L.append(f"## {title}")
        L.append("")
        modes = sorted({m for s in sums for m in s[subset]["extraction"]}, key=lambda m: MODES.index(m) if m in MODES else 9)
        L.append("| Model | Direct LLM | Direct + CoT | " + " | ".join(f"Facts→solver {m}" for m in modes) +
                 " | Proof verdict | Proof valid (strict) | Proof valid (ignoring NOT format) | Unsafe SUPPORTED (direct / CoT / " +
                 " / ".join(modes) + ") |")
        L.append("|---|---|---|" + "---|" * len(modes) + "---|---|---|---|")
        for s in sums:
            b = s[subset]
            ex = b["extraction"]
            c = lambda x, k="correct": f"{x[k]}/{x['n']}" if x and x.get("n") else "–"
            u = lambda x: str(x["unsafe_supported"]) if x and x.get("n") else "–"
            unsafe = [u(b["direct"]), u(b["direct_cot"])] + [u(ex.get(m)) for m in modes]
            L.append(f"| {s['run_info'].get('model', s['model_dir'])} | {c(b['direct'])} | {c(b['direct_cot'])} | " +
                     " | ".join(c(ex.get(m)) for m in modes) +
                     f" | {c(b['proofs'], 'verdict_correct')} | {c(b['proofs'], 'valid_strict')} | "
                     f"{c(b['proofs'], 'valid_ignoring_not_format')} | {' / '.join(unsafe)} |")
        L.append("")
    L.append(f"Solver on the hand-written facts: " +
             ", ".join(f"{s['all']['solver']['correct']}/{s['all']['solver']['n']}" for s in sums[:1]) +
             " (the reference; the same for every model).")
    L.append("")
    L.append("## Hard set: what each method answered")
    L.append("")
    for d in dirs:
        rows = [r for r in per_scenario_rows(d) if r["scenario_id"].startswith("HARD")]
        if not rows:
            continue
        L.append(f"### {load(d / 'run_info.json', {}).get('model', d.name)}")
        L.append("")
        modes = [k[len("llm_facts_"):] for k in rows[0] if k.startswith("llm_facts_")]
        L.append("| Scenario | Expected | Direct LLM | Direct + CoT | " + " | ".join(f"Facts→solver {m}" for m in modes) + " | Proof |")
        L.append("|---|---|---|---|" + "---|" * len(modes) + "---|")
        for r in rows:
            g = r["gold"]
            L.append(f"| {r['scenario_id']} | {g} | {mark(r['direct_llm'], g)} | {mark(r.get('direct_llm_cot'), g)} | " +
                     " | ".join(mark(r.get(f'llm_facts_{m}'), g) for m in modes) +
                     f" | {mark(r.get('proof_verdict'), g)} {r.get('proof_class') or ''} |")
        L.append("")
    return "\n".join(L)


# --------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", choices=sorted(PROVIDERS))
    ap.add_argument("--model")
    ap.add_argument("--experiments", default=",".join(EXPERIMENTS),
                    help=f"comma-separated subset of {EXPERIMENTS}")
    ap.add_argument("--modes", default=",".join(MODES), help=f"extraction modes, subset of {MODES}")
    ap.add_argument("--scenarios", choices=["all", "main", "hard"], default="all")
    ap.add_argument("--limit", type=int, help="only the first N scenarios (quick trial)")
    ap.add_argument("--max-completion-tokens", type=int, default=16384)
    ap.add_argument("--output", type=Path, help="default data/output/experiments/<model>")
    ap.add_argument("--add-to", type=Path, help="add NEW experiments to this existing model folder, even "
                    "if they run on another host (e.g. --add-to data/output/experiments/gpt-4o-mini)")
    ap.add_argument("--compare", action="store_true", help="only write the cross-model comparison")
    args = ap.parse_args()

    if args.compare:
        text = compare_all()
        OUT_ROOT.mkdir(parents=True, exist_ok=True)
        (OUT_ROOT / "comparison.md").write_text(text, encoding="utf-8")
        save(OUT_ROOT / "comparison.json", [model_summary(d) for d in model_dirs() if has_llm_results(d)])
        print(text)
        print(f"\nWrote {OUT_ROOT / 'comparison.md'}")
        return

    if not args.provider or not args.model:
        ap.error("--provider and --model are required (or use --compare)")
    experiments = [e.strip() for e in args.experiments.split(",") if e.strip()]
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    bad = [e for e in experiments if e not in EXPERIMENTS] + [m for m in modes if m not in MODES]
    if bad:
        ap.error(f"unknown experiment/mode: {bad}")

    scenarios = pick_scenarios(args.scenarios, args.limit)
    out = args.add_to or args.output or OUT_ROOT / model_slug(args.model)
    needs_llm = any(e in experiments for e in ("direct", "direct_cot", "extraction", "proofs"))
    llm = None
    if needs_llm:
        try:
            llm = LLMClient(args.provider, args.model, args.max_completion_tokens)
        except LLMUnavailable as exc:
            raise SystemExit(str(exc))

    settings = {"provider": args.provider, "model": args.model,
                "max_completion_tokens": args.max_completion_tokens,
                "temperature": "0 (falls back to the provider default if the model refuses; see each call)",
                "prompt_versions": {"direct": direct_verdict.DIRECT_PROMPT_VERSION,
                                    **({"direct_cot": direct_verdict.DIRECT_COT_PROMPT_VERSION}
                                       if "direct_cot" in experiments else {}),
                                    "extraction": "fact-extraction-v1 (baseline/grounded/loop)",
                                    "proofs": PROMPT_VERSION_V2},
                "extraction_modes": modes, "scenario_ids": [s.scenario_id for s in scenarios],
                "started_at": datetime.now(timezone.utc).isoformat()}
    check_settings(out / "run_info.json", settings, experiments, add_to=bool(args.add_to))

    try:
        if "solver" in experiments:
            run_solver(scenarios, out)
        if "direct" in experiments:
            run_direct(scenarios, out, llm)
        if "direct_cot" in experiments:
            run_direct(scenarios, out, llm, cot=True)
        if "extraction" in experiments:
            run_extraction(scenarios, out, llm, modes)
        if "level1" in experiments:
            run_level1(scenarios, out)
        if "proofs" in experiments:
            run_proofs(scenarios, out, llm)
    except KeyboardInterrupt:
        print("\nStopped. Everything so far is saved; run the same command again to continue.")
        sys.exit(1)
    except Exception:  # noqa: BLE001 - show the error, keep what is saved
        traceback.print_exc()
        print("\nThe run stopped on the error above. Everything so far is saved; "
              "run the same command again to continue.")
        sys.exit(1)
    finally:
        if llm is not None:
            info = load(out / "run_info.json", {})
            for e in experiments:
                if e in info.get("experiment_settings", {}):
                    info["experiment_settings"][e]["temperature"] = llm.temperature_used
            if not args.add_to:
                info["temperature"] = llm.temperature_used
            save(out / "run_info.json", info)

    report = model_report(out)
    (out / "report.md").write_text(report, encoding="utf-8")
    save(out / "summary.json", model_summary(out))
    print("\n" + report.split("## Exp 2")[0])
    print(f"Full report: {out / 'report.md'}")


if __name__ == "__main__":
    main()
