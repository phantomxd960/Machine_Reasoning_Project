# Exception 5 demonstration

Run from the repository root with the optional cvc5 dependency installed:

```console
python run_exception5_demo.py
```

Open `data/output/exception5_demo/report.html`. Machine-readable results are in
`report.json`; each completed solver call exports its SMT input and checked proof.
The runner fails if a reference result disagrees with a manually specified expected
label or if a deliberate failure check does not behave as expected.

## Presentation order

1. Start with `established`: expand the scenario, proposed facts, passages,
   intermediate solver conditions and proof status.
2. Show `blocked_age`, `unknown_age` and `conflicting_consent` for the four main
   checklist states. The unknown-age proposal deliberately ignores an unknown
   input: compare its conclusion with the solver on those same facts.
3. Show `blocked_with_unknown` and `blocked_with_conflict`: a decisive false
   requirement blocks the checklist, while the report retains missing/conflicting
   evidence. Then show both fear cases and incapacity.
4. Show `context_missing`: checklist satisfaction does not establish an offence.
5. Show `unsupported_quote`: a fabricated passage is rejected before proposed
   facts reach the solver.
6. Show `misread_real_quote`: a real passage can be misinterpreted. The quote
   gate passes, and the solver follows the wrong extracted fact. Only comparison
   with the hand-authored expected facts flags this error in this demo. This is
   a benchmark oracle, NOT a general semantic evidence validator.
7. Show the invalid-input and tampered-proof checks. INCONCLUSIVE is exercised
   with an explicitly injected unknown solver response; it is not a measured timeout.

The twelve scenarios are synthetic teaching examples, with unusually explicit
stipulations to isolate the reasoning. Expected states were manually authored for
the draft policy, not derived from the solver during the run and not independently
reviewed by a lawyer. They are not representative real-world evaluation data.

## What is and is not an LLM result

The default run makes no LLM calls. Every proposal is labelled
`SIMULATED_PROPOSALS_NO_LLM_CALLED`; some errors are deliberately injected. Do not
claim these outputs measure model accuracy or are previously recorded model runs.
No API credential was available when this demonstration was built.

Real responses can be imported using:

```console
python run_exception5_demo.py --responses responses.json --output data/output/exception5_demo_imported
```

The file must contain `origin`, `model`, and `proposals` keyed by every scenario ID.
Each proposal has this structure (a shortened example):

```json
{
  "origin": "Describe actual capture method and date",
  "model": "Actual model identifier",
  "proposals": {
    "established": {
      "facts": {
        "age_above_18": {"state": "YES", "quotes": ["The deceased was 25 years old."]}
      },
      "assessment": "UNRESOLVED",
      "explanation": "Short stated explanation referring to facts and draft rules."
    }
  }
}
```

This example is incomplete: supply all scenario IDs. Missing fact fields become
UNKNOWN. Imported provenance is explicitly user-declared, not authenticated.
For a genuine imported evaluation, save the
exact prompt, raw model response, model identifier, capture time and settings
alongside this file. Do not show the model expected labels or simulated proposals.

Alternatively, set `OPENAI_API_KEY` locally and run:

```console
python run_exception5_demo.py --live --model gpt-4o-mini
```

This makes twelve real API calls, defaulting to the project's existing model choice.
Live results go to `data/output/exception5_demo_live/`; `live_responses.json` stores
exact prompts, raw responses, returned model metadata and capture time. The model
receives the specification and narrative, never the expected labels. No key or
failed API call triggers a simulated fallback. Live execution has not been verified
against the service without a configured key. Capture logic is tested with a mock
client. The [official Chat Completions API reference](https://developers.openai.com/api/reference/python/resources/chat/subresources/completions/methods/create)
documents the JSON response mode; local validation still checks the schema and quotes.

Suggested prompt: read the v2 specification and supplied narrative as data; return
the schema above using only the nine permitted fields. Cite exact narrative
passages for each non-UNKNOWN state. Do not infer a negative from missing text.
Give a draft checklist assessment and a concise explanation, not a guilt verdict.
Use the same specification and instructions for every case. The explanation is
the model's stated rationale, not access to its private internal reasoning.

## Add a scenario

### Groq connection

The same runner also supports Groq through its
[OpenAI-compatible endpoint](https://console.groq.com/docs/openai).
In PowerShell, in the repository source folder, run the first line unchanged,
then paste the key only when prompted:

```powershell
$secret = Read-Host "Paste your Groq API key, then press Enter" -AsSecureString
$env:GROQ_API_KEY = [System.Net.NetworkCredential]::new("", $secret).Password
$env:PYTHONPATH = Join-Path (Get-Location) ".pilot_deps"
& "C:\Users\raipr\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" run_exception5_demo.py --live --provider groq
```

The default is `openai/gpt-oss-20b`, a Groq-hosted GPT-OSS model, not Llama.
For Groq GPT-OSS 20B/120B, the runner now requests a strict JSON schema with every
input field required and extra keys forbidden. This replaces the JSON-object
mode that produced a provider-side JSON validation error in the initial live
attempt. [Groq structured-output documentation](https://console.groq.com/docs/structured-outputs)
lists strict-mode support for these models. Other model/provider combinations
retain JSON-object mode. Quote validation and proof checking remain separate;
valid output structure does not establish correct facts. The exact requested
format is saved with each captured response.
Use `--model MODEL_ID` for another model your account can access. Groq's
[model catalogue](https://console.groq.com/docs/models) currently marks the main
Llama models as Enterprise; this integration does not grant access to them.

Groq outputs are saved separately in `data/output/exception5_demo_groq_live/`.
Capture metadata identifies Groq and the requested model; raw responses retain
the returned model ID. Only `GROQ_API_KEY` is used for Groq, never the OpenAI key.
The endpoint is explicitly set so an unrelated `OPENAI_BASE_URL` cannot redirect
the selected provider. Credentials are not written into the report.

The client permits two SDK retries for transient errors, including rate limits.
Persistent quota, authentication or model-access failures stop the live run;
there is no simulated fallback. Completed captures are checkpointed after each
response in `live_responses.json`. Use `--resume` to skip captured cases after an
interruption. The provider, model, specification, exact prompts and response format
must match the saved run; mismatches are rejected before any new calls.
The output budget is now explicitly 8192 tokens per new response. If the provider
reports truncation, resume with `--max-completion-tokens 16384`. Provider token
limits and quotas still apply. New captures record the chosen limit individually;
older captures with an unspecified provider-default limit are preserved unchanged.
Checkpoint writes use a temporary file followed by replacement. Completed model
responses, including malformed/refused responses, are retained for evaluation,
not selectively retried based on their answers.

```console
python run_exception5_demo.py --live --provider groq --resume --max-completion-tokens 8192
```
Provider routing is mock-tested; a real Groq run requires your configured key.

### Custom scenarios

Copy a case in `data/scenarios/exception5_demo.json`, assign a unique alphanumeric
or underscore ID, and edit its narrative, manually assessed evidence, supporting
quotes, prima-facie context and expected draft outcome. Supply a clearly labelled
simulation or imported response. Use `--cases path/to/cases.json` to run another
set. Assess expected facts and results before observing model output.

## Boundaries

### Explicit opposed-account guard

`bns_verifier/consent_evidence_guard.py` scans the full narrative for a bounded
English pattern: one witness reports that the deceased/victim agreed or consented,
followed by another witness denying that agreement or reporting non-agreement.
Matches generate source-located `REVIEW_REQUIRED` flags, independently of reference
labels and model quotations. The proposal is not accepted for automated use.
The report still computes the unmodified proposal's solver outcome as a clearly
labelled diagnostic comparison; it is not a cleared pipeline result.

The guard does not choose a witness, replace a fact, or certify absence of conflict
when no pattern matches. It is intentionally conservative and can request review
even if later context resolves the dispute. Paraphrases, named witnesses, multiple
incidents, timing, credibility and indirect speech need broader evidence modelling.
This rule was added after observing the live failure, so re-evaluating these cases
is a regression check, not an independent estimate of extraction accuracy.

The original response is preserved. This fixes automatic acceptance of the
recognized failure pattern; it does not make the model itself reliably extract
CONFLICT or solve the general semantic evidence-validation problem.

The report separates the solver on reference facts from the solver on proposed
facts. Quote matching verifies text occurrence ignoring capitalization only;
it leaves punctuation, whitespace, numbers and negation unchanged. Original
model quotes and narrative text are preserved. Comparison against expected
facts is possible only because these teaching cases have authored labels. Proof
checking establishes a computation under the draft policy, not factual truth or
legal correctness. This covers outcome categories and selected failures, not all
possible legal scenarios or all combinations of the nine inputs.
