"""Provider definitions for OpenAI-compatible and Gemini-style APIs.

Each provider is described by a base URL, the environment variable that
holds its API key, a default model, and the wire format it speaks.
Only the Python standard library is used.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    env_key: str
    default_model: str
    wire: str = "openai"  # "openai" or "gemini"
    balance_path: str = ""  # optional balance endpoint path


PROVIDERS = {
    "deepseek": Provider(
        name="deepseek",
        base_url="https://api.deepseek.com",
        env_key="DEEPSEEK_API_KEY",
        default_model="deepseek-chat",
        balance_path="/user/balance",
    ),
    "gemini": Provider(
        name="gemini",
        base_url="https://generativelanguage.googleapis.com",
        env_key="GEMINI_API_KEY",
        default_model="gemini-flash-latest",
        wire="gemini",
    ),
    "qwen": Provider(
        name="qwen",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        env_key="DASHSCOPE_API_KEY",
        default_model="qwen-plus",
    ),
    "kimi": Provider(
        name="kimi",
        base_url="https://api.moonshot.cn/v1",
        env_key="MOONSHOT_API_KEY",
        default_model="moonshot-v1-8k",
        balance_path="/users/me/balance",
    ),
    "glm": Provider(
        name="glm",
        base_url="https://open.bigmodel.cn/api/paas/v4",
        env_key="ZHIPU_API_KEY",
        default_model="glm-4-flash",
    ),
    "openai": Provider(
        name="openai",
        base_url="https://api.openai.com/v1",
        env_key="OPENAI_API_KEY",
        default_model="gpt-4o-mini",
    ),
    "grok": Provider(
        name="grok",
        base_url="https://api.x.ai/v1",
        env_key="XAI_API_KEY",
        default_model="grok-3-mini",
    ),
    # Doubao via Volcengine Ark (OpenAI-compatible). Ark model IDs are
    # versioned and many accounts call an inference-endpoint ID
    # (ep-...) instead, so override the model with --model or the
    # config file when the default is not enabled on your account.
    "doubao": Provider(
        name="doubao",
        base_url="https://ark.cn-beijing.volces.com/api/v3",
        env_key="ARK_API_KEY",
        default_model="doubao-seed-1-6-251015",
    ),
}


def get_provider(name, providers=None):
    providers = PROVIDERS if providers is None else providers
    try:
        return providers[name.lower()]
    except KeyError:
        raise ValueError(
            f"unknown provider {name!r}; choose from {', '.join(sorted(providers))}"
        ) from None
