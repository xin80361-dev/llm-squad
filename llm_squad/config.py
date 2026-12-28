"""Optional JSON config: default squad, model overrides, custom providers.

Looked up in this order:
1. the path passed with ``--config`` / ``LLM_SQUAD_CONFIG``
2. ``~/.config/llm-squad/config.json``

Example::

    {
      "default_providers": ["gemini", "deepseek", "doubao"],
      "providers": {
        "doubao": {"model": "ep-2026xxxxxx-xxxxx"},
        "myapi": {
          "base_url": "https://example.com/v1",
          "env_key": "MY_API_KEY",
          "model": "some-model"
        }
      }
    }

A ``providers`` entry whose name matches a built-in only overrides the
fields given (typically ``model`` — handy for Doubao, whose Ark model /
endpoint IDs change often). A new name defines a custom
OpenAI-compatible provider and must give ``base_url``, ``env_key`` and
``model``. API keys themselves are never read from the config file;
``env_key`` only names the environment variable that holds the key.
"""
import json
import os
from dataclasses import replace

from .providers import PROVIDERS, Provider

DEFAULT_PATH = os.path.join(
    os.path.expanduser("~"), ".config", "llm-squad", "config.json")


def load_config(path=None):
    """Return the config dict, or {} when no config file exists."""
    path = path or os.environ.get("LLM_SQUAD_CONFIG") or DEFAULT_PATH
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"cannot read config {path}: {e}") from None
    if not isinstance(data, dict):
        raise ValueError(f"config {path} must be a JSON object")
    return data


def resolve_providers(config=None):
    """Built-in providers merged with config overrides and customs."""
    providers = dict(PROVIDERS)
    for name, spec in (config or {}).get("providers", {}).items():
        name = name.lower()
        if not isinstance(spec, dict):
            raise ValueError(f"config provider {name!r} must be an object")
        model = spec.get("model") or spec.get("default_model")
        if name in providers:
            changes = {}
            if model:
                changes["default_model"] = model
            for field in ("base_url", "env_key", "wire", "balance_path"):
                if spec.get(field):
                    changes[field] = spec[field]
            providers[name] = replace(providers[name], **changes)
        else:
            missing = [k for k in ("base_url", "env_key") if not spec.get(k)]
            if not model:
                missing.append("model")
            if missing:
                raise ValueError(
                    f"config provider {name!r} is missing: "
                    + ", ".join(missing))
            providers[name] = Provider(
                name=name,
                base_url=spec["base_url"].rstrip("/"),
                env_key=spec["env_key"],
                default_model=model,
                wire=spec.get("wire", "openai"),
                balance_path=spec.get("balance_path", ""),
            )
    return providers


def default_providers(config=None):
    """Squad lineup from config, falling back to gemini,deepseek."""
    names = (config or {}).get("default_providers")
    if isinstance(names, list) and names:
        return [str(n).strip().lower() for n in names if str(n).strip()]
    return ["gemini", "deepseek"]
