"""HTTP client that talks to providers using only urllib."""
import json
import os
import urllib.error
import urllib.request

from .providers import get_provider


class ProviderError(RuntimeError):
    pass


def _request(url, api_key, body=None, header="Authorization", prefix="Bearer "):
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
        raise ProviderError(f"HTTP {e.code} from {url}: {detail}") from None
    except urllib.error.URLError as e:
        raise ProviderError(f"cannot reach {url}: {e.reason}") from None


def _api_key(provider):
    key = os.environ.get(provider.env_key, "").strip()
    if not key:
        raise ProviderError(f"set {provider.env_key} in your environment first")
    return key


def chat(provider_name, prompt, model=None, system=""):
    """Send one prompt to a provider and return the reply text."""
    provider = get_provider(provider_name)
    key = _api_key(provider)
    model = model or provider.default_model
    if provider.wire == "gemini":
        url = f"{provider.base_url}/v1beta/models/{model}:generateContent"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        data = _request(url, key, body, header="x-goog-api-key", prefix="")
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
    data = _request(url, key, {"model": model, "messages": messages})
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ProviderError(f"unexpected response: {data}") from None


def balance(provider_name):
    """Return the raw balance payload for providers that expose one."""
    provider = get_provider(provider_name)
    if not provider.balance_path:
        raise ProviderError(f"{provider.name} does not expose a balance endpoint")
    key = _api_key(provider)
    return _request(provider.base_url + provider.balance_path, key)
