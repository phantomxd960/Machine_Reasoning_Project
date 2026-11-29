"""
One way of calling an LLM, shared by every experiment and by the demo.

Why this exists: before, each experiment called the API slightly differently (one used
temperature 0, one used the default, one did not work with Groq, one failed on o3).
Every call now goes through `LLMClient.chat_json`, which

  * asks for temperature 0, and if the model refuses (o3 and other reasoning models),
    retries once at the provider default and RECORDS which temperature was used;
  * waits and retries on rate limits (Groq free tier), up to `max_rate_retries` times;
  * treats a cut-off, refused or non-JSON answer as invalid instead of guessing;
  * returns the parsed JSON together with a record of the call (model, temperature,
    tokens, finish reason, time), so results files show exactly how they were produced.

API keys are read from the environment only (OPENAI_API_KEY, GROQ_API_KEY) and are never
written to any file.
"""
import json
import os
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

# Every provider below speaks the OpenAI chat-completions format, so one client serves them all.
# Free tiers (check each console for current models and limits):
#   groq        console.groq.com           free tier, rate-limited
#   gemini      aistudio.google.com        free tier on Flash models
#   cerebras    cloud.cerebras.ai          free tier, short context on some models
#   openrouter  openrouter.ai              models whose id ends in ":free"
#   github      github.com/marketplace/models  free OpenAI models (e.g. "openai/gpt-4o-mini") with a
#               GitHub token that has the models:read permission; small daily limits, ~4K output tokens
#   ollama      ollama.com (runs on YOUR computer, no key, no limits; needs a strong enough PC)
PROVIDERS = {
    "openai": {"key_env": "OPENAI_API_KEY", "base_url": "https://api.openai.com/v1"},
    "groq": {"key_env": "GROQ_API_KEY", "base_url": "https://api.groq.com/openai/v1"},
    "gemini": {"key_env": "GEMINI_API_KEY", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/"},
    "cerebras": {"key_env": "CEREBRAS_API_KEY", "base_url": "https://api.cerebras.ai/v1"},
    "openrouter": {"key_env": "OPENROUTER_API_KEY", "base_url": "https://openrouter.ai/api/v1"},
    "github": {"key_env": "GITHUB_TOKEN", "base_url": "https://models.github.ai/inference",
               "headers": {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}},
    # Older GitHub Models address; model ids without the "openai/" prefix (e.g. "gpt-4o-mini").
    "github-azure": {"key_env": "GITHUB_TOKEN", "base_url": "https://models.inference.ai.azure.com"},
    "ollama": {"key_env": None, "base_url": "http://localhost:11434/v1"},
}


class LLMUnavailable(RuntimeError):
    """No API key, or the openai package is not installed."""


class OutOfCredit(RuntimeError):
    """The account's balance or quota is used up: retrying will not help."""


def model_slug(model: str) -> str:
    """'openai/gpt-oss-120b' -> 'gpt-oss-120b', 'o3-2025-04-16' -> 'o3-2025-04-16'."""
    return model.split("/")[-1].replace(":", "_")


class LLMClient:
    def __init__(self, provider: str, model: str, max_completion_tokens: int = 16384,
                 client: Any = None, max_rate_retries: int = 6, verbose: bool = True,
                 timeout: float = 600, max_timeout_retries: int = 3):
        if provider not in PROVIDERS:
            raise ValueError(f"provider must be one of {list(PROVIDERS)}")
        self.provider, self.model = provider, model
        self.max_completion_tokens = max_completion_tokens
        self.max_rate_retries = max_rate_retries
        # Long answers (proofs from reasoning models) can take minutes when a provider is busy.
        # Wait up to `timeout` seconds per try, and retry a timed-out or dropped request a few times.
        self.max_timeout_retries = max_timeout_retries
        self.verbose = verbose
        self._temperature_ok = True   # becomes False after the model refuses temperature=0
        self._client = client
        self._token_param = "max_completion_tokens"   # some providers only accept max_tokens
        self._json_mode = True                        # some models reject response_format
        if self._client is None:
            key_env = PROVIDERS[provider]["key_env"]
            key = os.getenv(key_env, "").strip() if key_env else "ollama"   # local Ollama needs no key
            if not key:
                raise LLMUnavailable(f"Set {key_env} first.")
            try:
                from openai import OpenAI
            except ImportError as exc:
                raise LLMUnavailable("pip install openai") from exc
            self._client = OpenAI(api_key=key, base_url=PROVIDERS[provider]["base_url"],
                                  default_headers=PROVIDERS[provider].get("headers"),
                                  timeout=timeout, max_retries=0)

    @property
    def temperature_used(self) -> Any:
        return 0 if self._temperature_ok else "provider default (model rejected temperature=0)"

    def describe(self) -> Dict[str, Any]:
        return {"provider": self.provider, "model": self.model,
                "max_completion_tokens": self.max_completion_tokens,
                "temperature": self.temperature_used, "json_mode": self._json_mode}

    # ------------------------------------------------------------------ the one call
    def _adapt(self, request: Dict[str, Any]) -> Dict[str, Any]:
        req = dict(request)
        if self._token_param != "max_completion_tokens":
            req[self._token_param] = req.pop("max_completion_tokens")
        if not self._json_mode:
            req.pop("response_format", None)
        return req

    def _create(self, request: Dict[str, Any]):
        attempt = 0
        timeouts = 0
        while True:
            req = self._adapt(request)
            try:
                if self._temperature_ok:
                    try:
                        return self._client.chat.completions.create(**req, temperature=0)
                    except Exception as exc:  # noqa: BLE001 - inspect the message, then re-raise
                        if "temperature" not in str(exc).lower():
                            raise
                        self._temperature_ok = False
                        if self.verbose:
                            print("  (model rejects temperature=0; using the provider default)", flush=True)
                return self._client.chat.completions.create(**req)
            except Exception as exc:  # noqa: BLE001
                text = str(exc).lower()
                kind = type(exc).__name__.lower()
                if ("timeout" in kind or "timed out" in text or "connection" in kind) and \
                        timeouts < self.max_timeout_retries:
                    timeouts += 1
                    if self.verbose:
                        print(f"  no reply in time ({type(exc).__name__}); retrying "
                              f"({timeouts}/{self.max_timeout_retries})", flush=True)
                    time.sleep(10)
                    continue
                # Parameter not supported by this provider/model: switch it off once, record it, retry.
                if "max_completion_tokens" in text and self._token_param == "max_completion_tokens" \
                        and ("unsupported" in text or "unknown" in text or "unrecognized" in text or "invalid" in text):
                    self._token_param = "max_tokens"
                    continue
                if "response_format" in text and self._json_mode and \
                        ("unsupported" in text or "not support" in text or "invalid" in text):
                    self._json_mode = False
                    if self.verbose:
                        print("  (model rejects JSON mode; asking for JSON in the prompt only)", flush=True)
                    continue
                # OpenAI also uses code 429 when the account has NO CREDIT left. Waiting cannot fix
                # that, so stop at once with a clear message instead of retrying.
                if any(k in text for k in ("insufficient_quota", "credit_balance", "no credits", "exceeded your current quota")):
                    raise OutOfCredit(f"The {self.provider} account has no API credit left. Add credit "
                                      "(or switch provider) and run the same command again.") from exc
                rate_limited = "429" in text or "rate limit" in text or "rate_limit" in text
                if not rate_limited or attempt >= self.max_rate_retries:
                    raise
                attempt += 1
                wait = _retry_after(str(exc)) or min(60, 5 * 2 ** attempt)
                if self.verbose:
                    print(f"  rate limited; waiting {wait:.0f}s (retry {attempt}/{self.max_rate_retries})", flush=True)
                time.sleep(wait)

    def chat_json(self, messages: List[Dict[str, str]],
                  response_format: Optional[Dict[str, Any]] = None) -> Tuple[Optional[Dict], Dict[str, Any]]:
        """Returns (parsed JSON or None if invalid, call record)."""
        request = {"model": self.model, "messages": messages,
                   "response_format": response_format or {"type": "json_object"},
                   "max_completion_tokens": self.max_completion_tokens}
        started = time.time()
        response = _as_completion(self._create(request), self.provider)
        choice = response.choices[0]
        content = choice.message.content
        usage = getattr(response, "usage", None)
        record = {
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "provider": self.provider, "model": self.model,
            "model_reported": getattr(response, "model", None),
            "temperature": self.temperature_used,
            "max_completion_tokens": self.max_completion_tokens,
            "finish_reason": choice.finish_reason,
            "json_mode": self._json_mode,
            "seconds": round(time.time() - started, 1),
            "usage": usage.model_dump() if hasattr(usage, "model_dump") else (usage if isinstance(usage, dict) else None),
            "content": content,
        }
        parsed = None
        if choice.finish_reason == "stop" and not getattr(choice.message, "refusal", None):
            parsed = parse_json(content)
        record["valid_json"] = parsed is not None
        return parsed, record


class UnexpectedReply(RuntimeError):
    """The provider answered with something that is not a chat completion (e.g. an error page)."""


def _as_completion(response: Any, provider: str) -> Any:
    """The openai library returns a plain string when a server replies without a JSON content type
    (GitHub Models has been seen to do this). Turn such a reply into a normal completion object, or
    stop with the server's own words so the cause is visible."""
    if not isinstance(response, (str, bytes)):
        return response
    text = response.decode("utf-8", "replace") if isinstance(response, bytes) else response
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if isinstance(data, dict) and data.get("choices"):
        # Plain objects with the few fields chat_json reads; no dependency on openai's classes.
        from types import SimpleNamespace as NS
        choices = [NS(finish_reason=c.get("finish_reason"),
                      message=NS(content=(c.get("message") or {}).get("content"),
                                 refusal=(c.get("message") or {}).get("refusal")))
                   for c in data["choices"]]
        return NS(choices=choices, model=data.get("model"), usage=data.get("usage"))
    raise UnexpectedReply(f"{provider} replied with something that is not a chat completion:\n"
                          f"{text[:600]}")


def parse_json(content: Optional[str]) -> Optional[Dict]:
    """Parse a JSON object; also accepts one wrapped in ```json fences or surrounded by text
    (models without JSON mode often do this). Anything else is invalid (None)."""
    if not content:
        return None
    try:
        obj = json.loads(content)
        return obj if isinstance(obj, dict) else None
    except ValueError:
        pass
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        obj = json.loads(text[start:end + 1])
        return obj if isinstance(obj, dict) else None
    except ValueError:
        return None


def _retry_after(message: str) -> Optional[float]:
    """Groq says e.g. 'Please try again in 7.66s' or 'in 1m2.5s'."""
    m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", message)
    if not m:
        return None
    return int(m.group(1) or 0) * 60 + float(m.group(2)) + 1
