"""
Check which GitHub Models address works with your token (one tiny request to each).

    $env:GITHUB_TOKEN = "github_pat_..."
    python check_github_models.py

It prints, for each address: the HTTP status, the content type and the start of the reply.
Your token is never printed. Use the provider marked WORKS with run_all_experiments.py.
"""
import json
import os

import httpx

TOKEN = os.getenv("GITHUB_TOKEN", "").strip()

TRIES = [
    ("github", "https://models.github.ai/inference/chat/completions", "openai/gpt-4o-mini",
     {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}),
    ("github-azure", "https://models.inference.ai.azure.com/chat/completions", "gpt-4o-mini", {}),
]


def main():
    if not TOKEN:
        print("GITHUB_TOKEN is not set in this window.")
        return
    body = {"model": None, "messages": [{"role": "user", "content": 'Reply with the JSON {"ok": true}'}],
            "max_tokens": 20}
    for provider, url, model, extra in TRIES:
        headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json", **extra}
        try:
            r = httpx.post(url, headers=headers, json={**body, "model": model}, timeout=60, follow_redirects=True)
        except Exception as exc:  # noqa: BLE001
            print(f"\n[{provider}] {url}\n  request failed: {exc}")
            continue
        text = r.text
        works = False
        try:
            works = bool(json.loads(text).get("choices"))
        except ValueError:
            pass
        print(f"\n[{provider}] {url}  model={model}")
        print(f"  status {r.status_code}, content-type {r.headers.get('content-type')}, "
              f"final url {r.url}")
        print(f"  reply: {text[:300]!r}")
        print("  -> WORKS" if works else "  -> does not work")


if __name__ == "__main__":
    main()
