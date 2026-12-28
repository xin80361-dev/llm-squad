"""HTTP client that talks to providers using only urllib."""
import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from .providers import get_provider

# HTTP statuses worth retrying: rate limits and transient server errors.
RETRYABLE_STATUSES = {408, 429, 500, 502, 503, 504}


class ProviderError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def _request(url, api_key, body=None, header="Authorization", prefix="Bearer ",
             retries=2, _sleep=time.sleep):
    """One HTTP request, retrying transient failures with backoff.

    Retries apply to rate limits (429), server errors (5xx) and network
    errors. Other HTTP errors (bad key, bad request...) fail immediately,
    because retrying them cannot help. ``retries`` is the number of extra
    attempts after the first, so the default tries up to 3 times.
    """
    attempt = 0
    while True:
        req = urllib.request.Request(url, method="POST" if body is not None else "GET")
        req.add_header(header, prefix + api_key)
        req.add_header("Accept", "application/json")
        if body is not None:
            req.data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                return json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500]
            if e.code not in RETRYABLE_STATUSES or attempt >= retries:
                raise ProviderError(
                    f"HTTP {e.code} from {url}: {detail}", status=e.code
                ) from None
        except urllib.error.URLError as e:
            if attempt >= retries:
                raise ProviderError(f"cannot reach {url}: {e.reason}") from None
        attempt += 1
        _sleep(min(2 ** attempt, 10))  # 2s, 4s, 8s... capped at 10s


def _api_key(provider):
    key = os.environ.get(provider.env_key, "").strip()
    if not key:
        raise ProviderError(f"set {provider.env_key} in your environment first")
    return key


def chat(provider_name, prompt, model=None, system="", retries=2, providers=None):
    """Send one prompt to a provider and return the reply text."""
    provider = get_provider(provider_name, providers)
    key = _api_key(provider)
    model = model or provider.default_model
    if provider.wire == "gemini":
        url = f"{provider.base_url}/v1beta/models/{model}:generateContent"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        data = _request(url, key, body, header="x-goog-api-key", prefix="",
                        retries=retries)
        try:
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError, TypeError):
            raise ProviderError(f"unexpected Gemini response: {data}") from None
    url = f"{provider.base_url}/chat/completions"
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    data = _request(url, key, {"model": model, "messages": messages},
                    retries=retries)
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ProviderError(f"unexpected response: {data}") from None


def squad(provider_names, prompt, system="", retries=2, parallel=True, providers=None):
    """Ask several providers the same prompt.

    Returns a list of ``(name, text, elapsed_seconds)`` in the order the
    providers were given. A provider that fails yields ``[error] ...`` as
    its text instead of raising, so one bad key never hides the other
    answers. With ``parallel`` (the default) all providers are asked at
    once, so total time is roughly the slowest provider, not the sum.
    """
    names = [n.strip() for n in provider_names if n and n.strip()]

    def ask_one(name):
        start = time.monotonic()
        try:
            text = chat(name, prompt, system=system, retries=retries,
                        providers=providers)
        except (ProviderError, ValueError) as e:
            text = f"[error] {e}"
        return name, text, time.monotonic() - start

    if parallel and len(names) > 1:
        with ThreadPoolExecutor(max_workers=len(names)) as pool:
            return list(pool.map(ask_one, names))  # map keeps input order
    return [ask_one(name) for name in names]


def balance(provider_name, providers=None):
    """Return the raw balance payload for providers that expose one."""
    provider = get_provider(provider_name, providers)
    if not provider.balance_path:
        raise ProviderError(f"{provider.name} does not expose a balance endpoint")
    key = _api_key(provider)
    return _request(provider.base_url + provider.balance_path, key)
