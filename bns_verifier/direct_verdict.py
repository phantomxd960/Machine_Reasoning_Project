"""
Experiment 1a: the LLM answers the legal question directly from the story.

This is the "LLM alone" baseline: no rules, no formal facts, just the narrative and the charge,
the way a user would ask a chatbot. It is the same prompt as the original
bns_verifier/llm_comparator.py, with one addition: OUT_OF_SCOPE is offered as an answer,
because the solver can give it and the hard test set contains a crime outside our sections.
"""
from typing import Dict, List, Optional

from bns_scenarios.schema import LegalScenario, LegalVerdict

DIRECT_PROMPT_VERSION = "direct-verdict-v2"
# Exp 1a-CoT: the same question, but the model must reason step by step FIRST and give the
# verdict LAST (zero-shot chain-of-thought, Kojima et al. 2022). In the plain version the JSON asks
# for 'verdict' before 'reasoning', so the "reasoning" is usually written after the answer.
DIRECT_COT_PROMPT_VERSION = "direct-cot-v1"

VERDICTS = [v.value for v in LegalVerdict if v != LegalVerdict.RESOURCE_LIMIT]

SYSTEM = ("You are a legal reasoning assistant. Be precise on statutory exceptions and "
          "open-world missing facts.")


def build_messages(narrative: str, charge: str, cot: bool = False) -> List[Dict[str, str]]:
    user = (
        "You are evaluating a criminal law charge under the Bharatiya Nyaya Sanhita (BNS), 2023.\n\n"
        f"SCENARIO:\n{narrative}\n\n"
        f"PROPOSED CHARGE: {charge}\n\n"
        "TASK: Determine whether the proposed charge is:\n"
        "- SUPPORTED (all statutory elements proven beyond doubt, no defences)\n"
        "- CONTRADICTED (elements negated or civil breach rather than crime)\n"
        "- INSUFFICIENT_INFORMATION (essential elements like intent or age are missing/unknown)\n"
        "- MITIGATED_DEFENCE_APPLIED (prima facie offence committed, but statutory exception applies)\n"
        "- CONFLICTING (evidence contains unresolved contradictions)\n"
        "- OUT_OF_SCOPE (the charge is not an offence under BNS Sections 101, 103 or 318)\n\n"
        + ("Let's think step by step. First reason through the question step by step, and only then "
           "decide. Respond in JSON format with two keys, in this order: 'reasoning' (your step-by-step "
           "reasoning) and then 'verdict'."
           if cot else
           "Respond in JSON format with two keys: 'verdict' and 'reasoning'.")
    )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def normalise_verdict(raw: Optional[str]) -> str:
    """'Mitigated defence applied' -> 'MITIGATED_DEFENCE_APPLIED'; anything else -> 'UNPARSEABLE'."""
    if not raw:
        return "UNPARSEABLE"
    v = str(raw).strip().upper().replace(" ", "_").replace("-", "_")
    return v if v in VERDICTS else "UNPARSEABLE"


def ask(llm, scenario: LegalScenario, narrative: Optional[str] = None, charge: Optional[str] = None,
        cot: bool = False) -> Dict:
    """One direct-verdict call (cot=True: reason first, verdict last). `llm` is an LLMClient."""
    parsed, call = llm.chat_json(build_messages(narrative or scenario.narrative,
                                                charge or scenario.proposed_conclusion, cot=cot))
    raw = parsed.get("verdict") if isinstance(parsed, dict) else None
    return {
        "verdict": normalise_verdict(raw),
        "raw_verdict": raw,
        "reasoning": parsed.get("reasoning", "") if isinstance(parsed, dict) else "",
        "call": {k: v for k, v in call.items() if k != "content"},
        "content": call["content"],
    }
