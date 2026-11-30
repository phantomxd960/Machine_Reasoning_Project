"""
Two-level error detection for LLM legal reasoning.

  Level 1, reading errors:   LLM-extracted facts   vs  the hand-written facts
  Level 2, reasoning errors: LLM proof steps       vs  the solver's values
                             (the LLM is given the hand-written facts, so no reading is involved)

Level 1 on the extraction runs already saved in data/output (real GPT-4o-mini and GPT-4o output):
    python run_two_level_evaluation.py

Add Level 2 after a live proof run (python run_proof_check_experiment.py --live --provider groq):
    python run_two_level_evaluation.py --proof-results data/output/proof_check_groq_live/results.json

New Level 1 extraction run with another model (needs that provider's API key):
    python run_two_level_evaluation.py --live-extraction --provider groq --model openai/gpt-oss-20b

Outputs: data/output/two_level_eval/report.md and level1_reading_errors.json
"""
import argparse
import json
import os
from pathlib import Path

from bns_scenarios.benchmark_suite import get_benchmark_scenarios
from bns_verifier.engine import LegalVerificationEngine
from bns_verifier.fact_error_analysis import FACT_ERROR_TYPES, analyse_scenario, summarise
from bns_verifier.llm_proof_checker import ERROR_TYPES
from run_exception5_demo import PROVIDERS

OUT = Path("data/output/two_level_eval")
SAVED_EXTRACTIONS = [Path("data/output/fact_extraction_eval.json"),
                     Path("data/output/fact_extraction_eval_gpt-4o.json")]


# --------------------------------------------------------------------------------------
# Level 1
# --------------------------------------------------------------------------------------
def run_live_extraction(provider: str, model: str, modes, out_dir: Path) -> Path:
    """Run the project's existing extractor (run_fact_extraction.py) against any provider."""
    from bns_verifier.fact_extractor import FactExtractor, NeuroSymbolicPipeline
    from run_fact_extraction import evaluate
    config = PROVIDERS[provider]
    key = os.getenv(config["key_env"], "").strip()
    if not key:
        raise SystemExit(f"Set {config['key_env']} first. There is no simulated fallback.")
    from openai import OpenAI
    client = OpenAI(api_key=key, base_url=config["base_url"], timeout=120, max_retries=2)
    pipeline = NeuroSymbolicPipeline(FactExtractor(model=model, client=client), LegalVerificationEngine())
    scenarios = get_benchmark_scenarios()
    payload = {"model": model, "provider": provider, "scenarios": len(scenarios),
               "modes": {m: evaluate(pipeline, scenarios, m) for m in modes}}
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"fact_extraction_{provider}_{model.replace('/', '_')}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def level1(paths) -> dict:
    scenarios = {s.scenario_id: s for s in get_benchmark_scenarios()}
    engine = LegalVerificationEngine()
    runs = []
    for path in paths:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        for mode, block in data["modes"].items():
            rows = []
            for rec in block["records"]:
                row = analyse_scenario(scenarios[rec["scenario_id"]], rec["extracted"], engine)
                row["saved_verdict"] = rec.get("verdict_from_extracted_facts")
                rows.append(row)
            runs.append({"source": Path(path).as_posix(), "model": data.get("model"), "mode": mode,
                         "summary": summarise(rows), "rows": rows})
    return {"runs": runs}


# --------------------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------------------
def _fmt_errors(errors):
    return "; ".join(f"{e['error']}: {' → '.join(e['atoms'])}" for e in errors) or "—"


def report(l1: dict, proof: dict, focus_mode: str) -> str:
    L = ["# Two-level error detection", "",
         "**Level 1 (reading):** the LLM reads the story and writes facts; each fact is compared "
         "with the hand-written facts, and the engine is rerun with each single error repaired to see "
         "whether it changes the verdict.",
         "**Level 2 (reasoning):** the LLM is given the hand-written facts and the rules and writes a "
         "proof; every step is checked against the solver.", ""]

    L += ["## Level 1: reading errors (real saved LLM extractions)", "",
          "| Model | Mode | Verdict correct | Unsafe convictions | Reading errors | Verdict-changing errors | "
          "Right verdict despite errors | ...of which errors cancel out |", "|---|---|---|---|---|---|---|---|"]
    for run in l1["runs"]:
        s = run["summary"]
        L.append(f"| {run['model']} | {run['mode']} | {s['verdict_correct']}/{s['scenarios']} | "
                 f"{s['unsafe_supported']} | {s['reading_errors']} | {s['verdict_changing_errors']} | "
                 f"{s['right_verdict_despite_reading_errors']} | {s['right_verdict_by_cancelling_errors']} |")

    L += ["", "### Which reading errors change the verdict", "",
          "| Error type | Meaning | " + " | ".join(f"{r['model']} {r['mode']}" for r in l1["runs"]) + " |",
          "|---|---|" + "---|" * len(l1["runs"])]
    for label, meaning in FACT_ERROR_TYPES.items():
        cells = []
        for r in l1["runs"]:
            total = r["summary"]["errors_by_type"].get(label, 0)
            changing = r["summary"]["verdict_changing_by_type"].get(label, 0)
            cells.append(f"{changing} of {total}" if total else "0")
        L.append(f"| {label} | {meaning} | " + " | ".join(cells) + " |")
    L += ["", "Cells read *verdict-changing of total*."]

    for run in [r for r in l1["runs"] if r["mode"] == focus_mode]:
        L += ["", f"### Per scenario: {run['model']}, {focus_mode} mode", "",
              "| Scenario | Correct verdict | Verdict from LLM facts | Verdict-changing reading errors |",
              "|---|---|---|---|"]
        for row in run["rows"]:
            mark = "" if row["verdict_correct"] else " ✗"
            L.append(f"| {row['scenario_id']} | {row['gold_verdict']} | {row['verdict_from_extracted']}{mark} | "
                     f"{_fmt_errors(row['verdict_changing_errors'])} |")

    L += ["", "## Level 2: reasoning errors (LLM proof given the hand-written facts)", ""]
    if not proof:
        L += ["Not run yet. Run `python run_proof_check_experiment.py --live --provider groq` with your "
              "API key, then rerun this script with `--proof-results "
              "data/output/proof_check_groq_live/results.json`.", ""]
    else:
        meta, s = proof["meta"], proof["summary"]
        L += [f"Model: {meta.get('model')} ({meta.get('origin')}), {s['checked']} proofs checked, "
              f"{s['invalid_responses']} invalid responses.", "",
              "| Measure | Count |", "|---|---|",
              f"| Verdict correct | {s['verdict_correct']} |",
              f"| Proof valid (no wrong step) | {s['proof_valid']} |",
              f"| Right verdict, flawed proof | {s['right_verdict_flawed_proof']} |", "",
              "| First error type | Proofs | Meaning |", "|---|---|---|"]
        for k, v in s["first_error_types"].items():
            L.append(f"| {k} | {v} | {ERROR_TYPES[k]} |")

        reading = {r["model"]: {row["scenario_id"]: row for row in r["rows"]}
                   for r in l1["runs"] if r["mode"] == focus_mode}
        models = list(reading)
        L += ["", f"### Both levels side by side (Section 101 scenarios; reading = {focus_mode} mode)", "",
              "| Scenario | " + " | ".join(f"Reading errors ({m})" for m in models) +
              " | First reasoning error | Where |", "|---|" + "---|" * len(models) + "---|---|"]
        for res in proof["results"]:
            sid = res["scenario_id"]
            cells = [_fmt_errors(reading[m][sid]["verdict_changing_errors"]) if sid in reading[m] else ""
                     for m in models]
            fe = (res.get("first_error") or {}) if res.get("status") == "CHECKED" else {"error": "INVALID_RESPONSE"}
            L.append(f"| {sid} | " + " | ".join(cells) +
                     f" | {fe.get('error', 'none')} | {fe.get('step_id', '')} |")

    L += ["", "## How to read this", "",
          "- A reading error that does not change the verdict is still an error: the pipeline was "
          "right for the wrong reason, and a slightly different case could expose it.",
          "- *Verdict-changing* means repairing that one error alone changes the engine's verdict. "
          "Errors that only matter in combination are counted as non-changing.",
          "- When a scenario has the right verdict but still lists a verdict-changing error, two errors "
          "cancel out (e.g. an invented defence defeated by an invented proviso). The verdict is right "
          "by luck; fixing only one of the errors breaks it.",
          "- WRONG_PREDICATE / WRONG_ARGUMENTS / WRONG_CONSTANT pair a missed fact with an invented one "
          "about the same people. This pairing is a heuristic; check the atoms listed.",
          "- The two levels use different inputs on purpose. Level 1 errors come from reading the story; "
          "Level 2 errors come from reasoning over correct facts. Neither is mixed into the other.",
          "- All scenarios and hand-written facts are self-authored and not legally validated."]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extraction", type=Path, nargs="*", default=None,
                    help="fact_extraction_eval*.json files (default: the two saved runs)")
    ap.add_argument("--proof-results", type=Path, default=None,
                    help="results.json from run_proof_check_experiment.py")
    ap.add_argument("--mode", default="loop", help="extraction mode shown per scenario")
    ap.add_argument("--live-extraction", action="store_true")
    ap.add_argument("--provider", choices=list(PROVIDERS), default="openai")
    ap.add_argument("--model", default=None)
    ap.add_argument("--output", type=Path, default=OUT)
    args = ap.parse_args()

    paths = list(args.extraction) if args.extraction else [p for p in SAVED_EXTRACTIONS if p.exists()]
    if args.live_extraction:
        model = args.model or PROVIDERS[args.provider]["model"]
        paths.append(run_live_extraction(args.provider, model, ["baseline", "grounded", "loop"], args.output))

    l1 = level1(paths)
    proof = json.loads(args.proof_results.read_text(encoding="utf-8")) if args.proof_results else None
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "level1_reading_errors.json").write_text(json.dumps(l1, indent=2), encoding="utf-8")
    text = report(l1, proof, args.mode)
    (args.output / "report.md").write_text(text, encoding="utf-8")
    print(text)
    print(f"Wrote {args.output}/")


if __name__ == "__main__":
    main()
