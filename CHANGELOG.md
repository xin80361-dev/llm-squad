# Changelog

## v0.4.0

- Doubao provider via Volcengine Ark (`ARK_API_KEY`,
  OpenAI-compatible). Ark model / endpoint IDs vary per account, so
  override with `--model` or the config file.
- Optional config file (`~/.config/llm-squad/config.json`,
  `--config PATH`, or `LLM_SQUAD_CONFIG`): default squad lineup,
  per-provider model overrides, and custom OpenAI-compatible
  providers. Keys still come from environment variables only.
  See `examples/config.example.json`.

## v0.3.0

- `squad` now asks providers in parallel (total time ≈ slowest provider,
  not the sum), prints per-provider elapsed time, and keeps answers in
  the order requested. `--serial` restores one-by-one.
- Automatic retries with backoff on rate limits (429), server errors
  (5xx) and network errors (`--retries N`, default 2); permanent errors
  such as a bad key still fail immediately.
- Unknown provider names now print a clean error instead of a traceback.

## v0.2.0

- Installable package: `pyproject.toml` with an `llm-squad` console
  command (`pip install .` or straight from GitHub).

## v0.1.0

- First release: `list`, `ask`, `squad`, `balance` commands.
- Providers: DeepSeek, Gemini, Qwen, Kimi, GLM, OpenAI, Grok.
- Pure Python standard library, zero dependencies.
