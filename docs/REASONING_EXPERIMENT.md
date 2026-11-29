# Identical-facts reasoning experiment

This experiment isolates draft-checklist reasoning from narrative extraction.
There are 16 fixed, unique structured fact sets. Each has all nine fields. The LLM
receives precisely those values, the full four-state operation rules, the six
equations and the conclusion mapping. cvc5 receives the same values and the v2
encoding of those rules. The model never sees the solver's answers, reference
labels, case names implying an answer, or another model's response.

Run from the source directory with the project runtime and `.pilot_deps` on
PYTHONPATH, as for the existing demo:

```console
python run_reasoning_experiment.py
python run_reasoning_experiment.py --live --provider groq
```

The first command makes no API calls and creates a solver-only preview at
`data/output/reasoning_groq_preview/report.html`. Every model answer is NOT_RUN.
The second makes 16 calls, requires GROQ_API_KEY, and uses the configured Groq
default GPT-OSS 20B. Results go to `data/output/reasoning_groq_live/report.html`.
This is a new experiment: the earlier narrative responses cannot be reused.

After an interruption:

```console
python run_reasoning_experiment.py --live --provider groq --resume
```

Use `--max-completion-tokens 16384` if needed. Captures retain the exact prompt,
raw response, requested token limit and timestamp. Resuming checks provider,
model, policy version, prompts and response format. No failed call becomes a
simulated answer. Invalid or refused completed responses remain in the evaluation;
they are not retried selectively to improve agreement.

## Reading the report

- AGREE: model and cvc5 produce the same final assessment.
- DISAGREE: different final assessments from the same input facts.
- INVALID_RESPONSE: missing, malformed, refused or unusable model output; not
  counted as a valid reasoning disagreement or silently excluded.
- NOT_RUN: solver-only preview; no empirical model result yet.

Expand a case to see scope, causal defect, known defect, invalidity, clear and
checklist calculations in a table. These steps evaluate the policy functions;
their final answer is checked against cvc5's result. They are not cvc5's internal
search history. The independently accepted Alethe proof is linked separately.
Model intermediate steps are stated calculations, not guaranteed faithful access
to private internal reasoning. Intermediate mistakes are reported even if the
final answers match. The full request rules are saved in `rules.txt`.

The fixed set covers all four checklist outcomes and selected combinations of
AND/OR/NOT precedence. It is not exhaustive over 4^9 inputs, independently held
out from development, or a test of real legal correctness. Agreement is a valid
research result; do not search only for failures and conceal successful cases.
Report model ID, prompt and decoding format, case count, invalid responses, final
agreement and step discrepancies. One run does not establish statistical reliability.
