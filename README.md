# llm-squad

Dispatch tasks to multiple LLM providers from one small CLI. Pure Python
standard library, no dependencies.

[中文说明](#中文说明)

## Why

If you juggle several AI accounts (Gemini, DeepSeek, Qwen, Kimi, GLM,
OpenAI, Grok...), each with its own key, quota and balance, llm-squad
gives you one command to ask any of them, compare answers side by side,
and check balances where the provider exposes them.

## Install

```bash
pip install git+https://github.com/xin80361-dev/llm-squad.git
# or, from a clone:
pip install .
```

## Quick start

```bash
export DEEPSEEK_API_KEY=sk-...
export GEMINI_API_KEY=AIza...

llm-squad list
llm-squad ask deepseek "用一句话解释什么是复利"
llm-squad ask gemini "Summarize the plot of Hamlet in one sentence"
llm-squad squad "写一首关于秋天的五言绝句" --providers gemini,deepseek,qwen
llm-squad balance deepseek
```

`squad` asks every provider **in parallel** and prints each answer with
how long that provider took, so comparing three models costs about the
slowest one's time, not the sum. One provider failing (missing key, no
balance) shows as `[error] ...` and never hides the other answers.
Transient failures — rate limits (429), server errors, network drops —
are retried automatically with backoff (`--retries N`, default 2);
permanent errors like a bad key fail fast. Use `--serial` to ask
providers one by one.

## Providers

| Provider | Env var | Default model | Balance check |
| --- | --- | --- | --- |
| deepseek | `DEEPSEEK_API_KEY` | deepseek-chat | yes |
| gemini | `GEMINI_API_KEY` | gemini-flash-latest | no |
| qwen | `DASHSCOPE_API_KEY` | qwen-plus | no |
| kimi | `MOONSHOT_API_KEY` | moonshot-v1-8k | yes |
| glm | `ZHIPU_API_KEY` | glm-4-flash | no |
| openai | `OPENAI_API_KEY` | gpt-4o-mini | no |
| grok | `XAI_API_KEY` | grok-3-mini | no |

Keys are read from environment variables only and never stored.

## Tests

```bash
python3 -m unittest discover -s tests
```

## 中文说明

llm-squad 是一个多模型 AI 调度小工具：一条命令把任务派给 Gemini、
DeepSeek、通义千问、Kimi、智谱 GLM、OpenAI、Grok 等不同模型，
可以单问、可以让多个模型同时回答对比、可以查支持的余额接口。
`squad` 是并行问的，还会显示每个模型用了几秒；某一家失败只标
`[error]`，不影响其他家的回答。限流、服务器错误、网络抖动会自动
重试（`--retries` 可调），key 填错这类错误直接报错不重试。
纯 Python 标准库，零依赖。API key 只从环境变量读取，不落盘。

## License

MIT
