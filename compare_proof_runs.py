"""Compare Level 2 (proof-checking) runs across models.

Reads every  data/output/proofs/<model>/<run>/results.json  (plus responses.json)
and writes a cross-model comparison to  data/output/proofs/comparison/.

It does NOT re-check any proof: it only reads the checker's saved verdicts.
On top of the strict checker result it adds one extra, clearly separate view:

  "negation-format" errors -- the model wrote a separate step such as
  "NOT ProvocationVoluntarilySought(A)" with no rule id (or with rules=["NOT"]
  or basis="NOT"). The prompt explains how NOT works but gives no way to write a
  negation as its own step, so the checker flags these as MALFORMED_STEP /
  UNKNOWN_RULE. We check whether the value the model gave is actually the
  negation of the true value. If it is, the step is a format problem only.

A proof is then put in one of three classes:
  VALID        no root errors at all (strict checker)
  FORMAT_ONLY  every root error is a negation-format error with a correct value
  SUBSTANTIVE  at least one other root error

Usage (from the source folder):
    python compare_proof_runs.py
    python compare_proof_runs.py --runs gpt-4o-mini/run1 o3/run1 o3/run2
"""

import argparse
import ast
import json
from collections import Counter, defaultdict
from pathlib import Path

PROOFS_DIR = Path("data/output/proofs")
OUT_DIR = PROOFS_DIR / "comparison"

# Folders that are not model runs, or incomplete runs, are skipped by default.
SKIP = {"comparison", "qwen3.8-27b"}

NEGATE = {"TRUE": "FALSE", "FALSE": "TRUE", "UNKNOWN": "UNKNOWN", "CONFLICT": "CONFLICT"}
FORMAT_LABELS = {"MALFORMED_STEP", "UNKNOWN_RULE", "BAD_REFERENCE"}


def norm(atom):
    return atom.replace(" ", "")


def load_answer(record):
    ans = record.get("answer")
    if isinstance(ans, str):
        try:
            ans = json.loads(ans)
        except json.JSONDecodeError:
            ans = ast.literal_eval(ans)
    return ans or {}


def find_runs():
    runs = []
    for results in sorted(PROOFS_DIR.glob("*/*/results.json")):
        model_dir = results.parent.parent.name
        if model_dir not in SKIP:
            runs.append(results.parent)
    # The first gpt-4o-mini run was saved as smoke_test (before per-model folders existed).
    smoke = PROOFS_DIR / "smoke_test" / "results.json"
    if smoke.exists() and not (PROOFS_DIR / "gpt-4o-mini" / "run1").exists():
        runs.insert(0, smoke.parent)
    return runs


def run_label(run_dir):
    if run_dir.name == "smoke_test":
        return "gpt-4o-mini/run1"
    return f"{run_dir.parent.name}/{run_dir.name}"


def is_negation_format_error(err, llm_step, true_values):
    """True if this root error is only about how a correct NOT step was written."""
    if err.get("error") not in FORMAT_LABELS or llm_step is None:
        return False
    claim = llm_step.get("claim", "").strip()
    if not claim.startswith("NOT "):
        return False
    inner = norm(claim[4:])
    true_inner = true_values.get(inner)
    return true_inner is not None and NEGATE[true_inner] == llm_step.get("value")


def classify_run(run_dir):
    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    responses = json.loads((run_dir / "responses.json").read_text(encoding="utf-8"))
    first_record = next(iter(responses["records"].values()))

    per_scenario = {}
    for res in results["results"]:
        sid = res["scenario_id"]
        answer = load_answer(responses["records"].get(sid, {}))
        llm_steps = {s.get("id"): s for s in answer.get("steps", [])}
        true_values = {norm(s["claim"]): s["true_value"] for s in res["steps"] if s.get("true_value")}

        substantive = []
        format_only = []
        for err in res["root_errors"]:
            step = llm_steps.get(err.get("step_id"))
            if is_negation_format_error(err, step, true_values):
                format_only.append(err["error"])
            else:
                substantive.append(err["error"])

        if not res["root_errors"]:
            cls = "VALID"
        elif not substantive:
            cls = "FORMAT_ONLY"
        else:
            cls = "SUBSTANTIVE"

        first = res["first_error"]
        per_scenario[sid] = {
            "expected": res["expected_verdict"],
            "llm": res["llm_verdict"],
            "verdict_correct": res["verdict_correct"],
            "class": cls,
            "first_error": first.get("error") if isinstance(first, dict) else None,
            "substantive_errors": substantive,
            "negation_format_errors": format_only,
        }

    return {
        "label": run_label(run_dir),
        "model": results["meta"]["model"],
        "provider": results["meta"].get("provider"),
        "max_completion_tokens": first_record.get("max_completion_tokens"),
        "temperature": first_record.get("temperature"),
        "summary": results["summary"],
        "scenarios": per_scenario,
    }


def run_row(run):
    sc = run["scenarios"].values()
    n = len(run["scenarios"])
    classes = Counter(s["class"] for s in sc)
    right = [s for s in sc if s["verdict_correct"]]
    return {
        "run": run["label"],
        "model": run["model"],
        "n": n,
        "verdict_correct": len(right),
        "valid_strict": classes["VALID"],
        "valid_if_negation_format_ignored": classes["VALID"] + classes["FORMAT_ONLY"],
        "substantive_error_proofs": classes["SUBSTANTIVE"],
        "right_verdict_substantive_error": sum(1 for s in right if s["class"] == "SUBSTANTIVE"),
        "wrong_verdict": n - len(right),
    }


def consistency(runs):
    """For models with 2+ runs: how often do the runs agree, per scenario?"""
    by_model = defaultdict(list)
    for r in runs:
        by_model[r["label"].split("/")[0]].append(r)
    out = {}
    for model, rs in by_model.items():
        if len(rs) < 2:
            continue
        sids = sorted(set.intersection(*(set(r["scenarios"]) for r in rs)))
        same_verdict = [s for s in sids if len({r["scenarios"][s]["llm"] for r in rs}) == 1]
        same_class = [s for s in sids if len({r["scenarios"][s]["class"] for r in rs}) == 1]
        flips = {s: [r["scenarios"][s]["llm"] for r in rs] for s in sids if s not in same_verdict}
        out[model] = {
            "runs": [r["label"] for r in rs],
            "scenarios": len(sids),
            "same_verdict": len(same_verdict),
            "same_proof_class": len(same_class),
            "verdict_flips": flips,
        }
    return out


def markdown(runs, rows, cons):
    lines = ["# Level 2 cross-model comparison (Section 101 proofs)", ""]
    lines.append("Generated by `compare_proof_runs.py` from the saved checker results (checker v2). "
                 "One row per run; 19 Section 101 scenarios each.")
    lines.append("")
    lines.append("| Run | Model | Verdict correct | Valid proof (strict) | Valid if NOT-step format ignored "
                 "| Proofs with a substantive error | Right verdict, substantive error | Wrong verdict |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in rows:
        lines.append(f"| {r['run']} | {r['model']} | {r['verdict_correct']}/{r['n']} | {r['valid_strict']}/{r['n']} "
                     f"| {r['valid_if_negation_format_ignored']}/{r['n']} | {r['substantive_error_proofs']} "
                     f"| {r['right_verdict_substantive_error']} | {r['wrong_verdict']} |")
    lines.append("")
    lines.append("**Run settings**")
    lines.append("")
    for run in runs:
        lines.append(f"- {run['label']}: provider={run['provider']}, max_completion_tokens="
                     f"{run['max_completion_tokens']}, temperature={run['temperature']}")
    lines.append("")

    lines.append("## Substantive first-error types (all runs)")
    lines.append("")
    lines.append("| Run | Error types (count of proofs whose root errors include it) |")
    lines.append("|---|---|")
    for run in runs:
        c = Counter()
        for s in run["scenarios"].values():
            for e in set(s["substantive_errors"]):
                c[e] += 1
        lines.append(f"| {run['label']} | " + (", ".join(f"{k} {v}" for k, v in c.most_common()) or "none") + " |")
    lines.append("")

    lines.append("## Per-scenario matrix")
    lines.append("")
    lines.append("Cell = LLM verdict (✓ right / ✗ wrong) and proof class: V valid, f format-only, "
                 "S substantive error (first error shown).")
    lines.append("")
    sids = sorted(runs[0]["scenarios"])
    lines.append("| Scenario | Expected | " + " | ".join(r["label"] for r in runs) + " |")
    lines.append("|---|---|" + "---|" * len(runs))
    short = {"VALID": "V", "FORMAT_ONLY": "f", "SUBSTANTIVE": "S"}
    for sid in sids:
        cells = []
        for r in runs:
            s = r["scenarios"].get(sid)
            if s is None:
                cells.append("–")
                continue
            mark = "✓" if s["verdict_correct"] else "✗ " + str(s["llm"])
            cls = short[s["class"]]
            if s["class"] == "SUBSTANTIVE":
                cls += " " + s["substantive_errors"][0]
            cells.append(f"{mark} {cls}")
        lines.append(f"| {sid[-3:]} | {runs[0]['scenarios'][sid]['expected']} | " + " | ".join(cells) + " |")
    lines.append("")

    if cons:
        lines.append("## Run-to-run consistency")
        lines.append("")
        for model, c in cons.items():
            lines.append(f"- **{model}** ({', '.join(c['runs'])}): same verdict in {c['same_verdict']}/"
                         f"{c['scenarios']}, same proof class in {c['same_proof_class']}/{c['scenarios']}.")
            for sid, vs in c["verdict_flips"].items():
                lines.append(f"  - {sid}: " + " → ".join(vs))
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="*", help="run folders relative to data/output/proofs (default: all)")
    args = ap.parse_args()

    run_dirs = [PROOFS_DIR / r for r in args.runs] if args.runs else find_runs()
    runs = sorted((classify_run(d) for d in run_dirs), key=lambda r: r["label"])
    rows = [run_row(r) for r in runs]
    cons = consistency(runs)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "comparison.json").write_text(
        json.dumps({"rows": rows, "consistency": cons, "runs": runs}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    (OUT_DIR / "comparison.md").write_text(markdown(runs, rows, cons), encoding="utf-8")

    for r in rows:
        print(f"{r['run']:22s} verdict {r['verdict_correct']:2d}/{r['n']}  valid {r['valid_strict']:2d}  "
              f"valid(ignoring NOT-format) {r['valid_if_negation_format_ignored']:2d}  "
              f"substantive {r['substantive_error_proofs']:2d}  wrong verdict {r['wrong_verdict']}")
    print(f"Wrote {OUT_DIR / 'comparison.md'}")


if __name__ == "__main__":
    main()
