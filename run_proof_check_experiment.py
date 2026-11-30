"""
Detect errors in LLM-written Section 101 proofs.

Offline (no API calls; tests the checker with errors inserted by code):
    python run_proof_check_experiment.py
    python run_proof_check_experiment.py --scenarios all      # 19 main + 13 hard questions

Live (asks an LLM to write a proof for each Section 101 scenario, then checks it):
    python run_proof_check_experiment.py --live --provider groq
    python run_proof_check_experiment.py --live --provider openai --model gpt-4o-mini
    python run_proof_check_experiment.py --live --provider groq --resume     # after an interruption

Check proofs you captured elsewhere (same shape as responses.json):
    python run_proof_check_experiment.py --responses my_responses.json

The LLM gets the hand-written scenario facts, never the narrative, so every error the
checker finds is a reasoning error, not a reading error. It never sees the expected
verdict or the reference proof.
"""
import argparse
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from bns_verifier.llm_proof_checker import ERROR_TYPES, check_proof, error_group
from bns_verifier.proof_experiment import (
    PROMPT_VERSION, build_messages, reference_proof, response_format, run_mutation_suite,
    section101_scenarios)
from run_exception5_demo import PROVIDERS

OUT = Path("data/output")


# --------------------------------------------------------------------------------------
# Capturing live LLM proofs
# --------------------------------------------------------------------------------------
def capture(scenarios, out_dir: Path, provider: str, model: str, resume: bool = False,
            budget: int = 8192, client=None) -> dict:
    config = PROVIDERS[provider]
    fmt = response_format(provider, model)
    checkpoint = out_dir / "responses.json"
    data = {"prompt_version": PROMPT_VERSION, "provider": provider, "model": model,
            "origin": f"LIVE_{provider.upper()}_API", "records": {}}
    if resume and checkpoint.exists():
        saved = json.loads(checkpoint.read_text(encoding="utf-8"))
        for key in ("prompt_version", "provider", "model"):
            if saved.get(key) != data[key]:
                raise ValueError(f"Cannot resume: saved {key} differs")
        data = saved
    if client is None and len(data["records"]) < len(scenarios):
        key = os.getenv(config["key_env"], "").strip()
        if not key:
            raise RuntimeError(f"Set {config['key_env']} first. There is no simulated fallback.")
        from openai import OpenAI
        client = OpenAI(api_key=key, base_url=config["base_url"], timeout=120, max_retries=2)

    out_dir.mkdir(parents=True, exist_ok=True)
    for sc in scenarios:
        if sc.scenario_id in data["records"]:
            print("Reusing", sc.scenario_id, flush=True)
            continue
        print("Capturing", sc.scenario_id, flush=True)
        messages = build_messages(sc)
        request = dict(model=model, messages=messages, response_format=fmt, max_completion_tokens=budget)
        try:
            response = client.chat.completions.create(**request, temperature=0)
            temperature = 0
        except Exception as exc:
            # Some reasoning models only accept their default temperature. Retry once without it
            # and record that the run was not at temperature 0. Any other error stops the run.
            if "temperature" not in str(exc).lower():
                raise
            print("  model rejects temperature=0; using the provider default", flush=True)
            response = client.chat.completions.create(**request)
            temperature = "provider default (model rejected temperature=0)"
        choice = response.choices[0]
        try:
            if choice.finish_reason != "stop" or getattr(choice.message, "refusal", None):
                raise ValueError("Incomplete or refused response")
            answer = json.loads(choice.message.content)
        except (TypeError, ValueError):
            answer = None
        data["records"][sc.scenario_id] = {
            "messages": messages, "response_format": fmt, "max_completion_tokens": budget,
            "temperature": temperature,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "raw_response": response.model_dump(mode="json"), "answer": answer}
        tmp = checkpoint.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(checkpoint)
    return data


# --------------------------------------------------------------------------------------
# Checking and summarising
# --------------------------------------------------------------------------------------
def check_all(scenarios, records: dict) -> list:
    results = []
    for sc in scenarios:
        rec = records.get(sc.scenario_id)
        if rec is None:
            continue
        answer = rec.get("answer")
        if answer is None:
            results.append({"scenario_id": sc.scenario_id, "status": "INVALID_RESPONSE"})
            continue
        res = check_proof(sc.facts, sc.proposed_conclusion, answer, sc.scenario_id).to_dict()
        res["status"] = "CHECKED"
        results.append(res)
    return results


def summarize(results: list) -> dict:
    checked = [r for r in results if r["status"] == "CHECKED"]
    first = Counter(r["first_error"]["error"] for r in checked if r["first_error"])
    every = Counter(e["error"] for r in checked for e in r["root_errors"])
    substantive = [next((e for e in r["root_errors"] if error_group(e["error"]) in ("REASONING", "COVERAGE")), None)
                   for r in checked]
    return {
        "responses": len(results),
        "invalid_responses": sum(r["status"] != "CHECKED" for r in results),
        "checked": len(checked),
        "verdict_correct": sum(r["verdict_correct"] for r in checked),
        "proof_valid": sum(r["proof_valid"] for r in checked),
        "right_verdict_flawed_proof": sum(r["verdict_correct"] and not r["proof_valid"] for r in checked),
        "wrong_verdict": sum(not r["verdict_correct"] for r in checked),
        "proofs_with_reasoning_or_coverage_error": sum(e is not None for e in substantive),
        "first_error_group": dict(Counter(error_group(r["first_error"]["error"]) for r in checked
                                          if r["first_error"]).most_common()),
        "first_substantive_error_types": dict(Counter(e["error"] for e in substantive if e).most_common()),
        "first_error_types": dict(first.most_common()),
        "all_root_error_types": dict(every.most_common()),
        "propagated_steps": sum(len(r["propagated_steps"]) for r in checked),
    }


def markdown_report(title: str, meta: dict, summary: dict, results: list) -> str:
    lines = [f"# {title}", ""]
    for k, v in meta.items():
        lines.append(f"- **{k}**: {v}")
    lines += ["", "## Summary", "", "| Measure | Count |", "|---|---|"]
    for k, v in summary.items():
        if not isinstance(v, dict):
            lines.append(f"| {k.replace('_', ' ')} | {v} |")
    lines += ["", "## First error per proof", "", "| Error type | Group | Proofs | Meaning |", "|---|---|---|---|"]
    for k, v in summary["first_error_types"].items():
        lines.append(f"| {k} | {error_group(k)} | {v} | {ERROR_TYPES[k]} |")
    lines += ["", "## First reasoning or coverage error per proof (format and justification slips skipped)", "",
              "| Error type | Proofs |", "|---|---|"]
    for k, v in summary["first_substantive_error_types"].items():
        lines.append(f"| {k} | {v} |")
    lines += ["", "## Per scenario", "",
              "| Scenario | Expected | LLM verdict | Proof valid | First error | Where | Detail | Inherited steps |",
              "|---|---|---|---|---|---|---|---|"]
    for r in results:
        if r["status"] != "CHECKED":
            lines.append(f"| {r['scenario_id']} | | | | INVALID_RESPONSE | | | |")
            continue
        fe = r["first_error"] or {}
        lines.append(f"| {r['scenario_id']} | {r['expected_verdict']} | {r['llm_verdict']} | "
                     f"{'yes' if r['proof_valid'] else 'no'} | {fe.get('error', '')} | "
                     f"{fe.get('step_id', '')} | {fe.get('detail', '').replace('|', '/')} | "
                     f"{len(r['propagated_steps'])} |")
    return "\n".join(lines) + "\n"


def write(out_dir: Path, name: str, obj):
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    if isinstance(obj, str):
        path.write_text(obj, encoding="utf-8")
    else:
        path.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    return path


# --------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", action="store_true", help="call an LLM (needs an API key)")
    ap.add_argument("--provider", choices=list(PROVIDERS), default="groq")
    ap.add_argument("--model", default=None)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-completion-tokens", type=int, default=8192)
    ap.add_argument("--responses", type=Path, help="check a saved responses.json instead of calling an LLM")
    ap.add_argument("--output", type=Path, default=None)
    ap.add_argument("--scenarios", choices=["main", "all"], default="main",
                    help="main: Section 101 questions of the main benchmark (default); all: also the hard set")
    args = ap.parse_args()
    if args.scenarios == "all":
        from bns_scenarios.hard_suite import get_all_scenarios
        scenarios = section101_scenarios(get_all_scenarios())
    else:
        scenarios = section101_scenarios()

    if not args.live and not args.responses:
        out = args.output or OUT / "proof_check_offline"
        suite = run_mutation_suite(scenarios)
        refs = {sc.scenario_id: reference_proof(sc.facts, sc.proposed_conclusion) for sc in scenarios}
        write(out, "reference_proofs.json", refs)
        write(out, "mutation_suite.json", suite)
        lines = ["# Checker self-test (errors inserted by code, no LLM)", "",
                 f"- Reference proofs accepted: {suite['reference_proofs_accepted']} / {len(scenarios)}",
                 f"- Inserted errors: {suite['mutation_cases']}",
                 f"- Detected: {suite['detected']}",
                 f"- Correct label at the correct step: {suite['correct_label_and_step']}", "",
                 "| Inserted error | Cases | Detected | Correct label and step |", "|---|---|---|---|"]
        for k, v in suite["by_mutation"].items():
            lines.append(f"| {k} | {v['cases']} | {v['detected']} | {v['correct_label']} |")
        lines += ["", "This measures whether the checker implements its error taxonomy. "
                  "It says nothing about how often an LLM makes each error."]
        write(out, "report.md", "\n".join(lines) + "\n")
        print("\n".join(lines))
        print(f"\nWrote {out}/")
        return

    if args.responses:
        data = json.loads(args.responses.read_text(encoding="utf-8"))
        out = args.output or args.responses.parent
    else:
        model = args.model or PROVIDERS[args.provider]["model"]
        out = args.output or OUT / f"proof_check_{args.provider}_live"
        data = capture(scenarios, out, args.provider, model, args.resume, args.max_completion_tokens)

    results = check_all(scenarios, data["records"])
    summary = summarize(results)
    meta = {"origin": data.get("origin", "IMPORTED"), "provider": data.get("provider"),
            "model": data.get("model"), "prompt_version": data.get("prompt_version"),
            "scenarios": len(scenarios)}
    write(out, "results.json", {"meta": meta, "summary": summary, "results": results})
    report = markdown_report("LLM proof check: Section 101", meta, summary, results)
    write(out, "report.md", report)
    print(report)
    print(f"Wrote {out}/")


if __name__ == "__main__":
    main()
