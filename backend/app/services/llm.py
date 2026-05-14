from __future__ import annotations
import os, yaml
from pathlib import Path
from dataclasses import dataclass
from openai import OpenAI

@dataclass
class ProviderConfig:
    name: str
    base_url: str
    api_key: str
    model: str

class LLMConfigError(RuntimeError):
    pass

class LLMConfig:
    def __init__(self, path: str | Path = "config/llm.yaml"):
        with open(path, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f)
        self.default = raw["default"]
        self.routing = raw.get("routing", {})
        self.providers: dict[str, ProviderConfig] = {}
        for name, cfg in raw["providers"].items():
            key = os.getenv(cfg["api_key_env"], "")
            self.providers[name] = ProviderConfig(
                name=name, base_url=cfg["base_url"], api_key=key, model=cfg["model"]
            )

    def get(self, task: str | None = None) -> ProviderConfig:
        provider_name = self.routing.get(task) if task else None
        provider_name = provider_name or self.default
        cfg = self.providers.get(provider_name)
        if not cfg or not cfg.api_key:
            # fall back to default
            cfg = self.providers[self.default]
        if not cfg.api_key:
            raise LLMConfigError(f"No API key configured for provider '{cfg.name}'")
        return cfg


class LLMClient:
    def __init__(self, provider: ProviderConfig):
        self.provider = provider
        self._client = OpenAI(base_url=provider.base_url, api_key=provider.api_key)

    def chat(self, messages: list[dict], *, json_mode: bool = False, **kwargs) -> str:
        params = dict(model=self.provider.model, messages=messages, **kwargs)
        if json_mode:
            params["response_format"] = {"type": "json_object"}
        resp = self._client.chat.completions.create(**params)
        return resp.choices[0].message.content or ""


_config: LLMConfig | None = None

def get_llm(task: str | None = None, *, config_path: str | None = None) -> LLMClient:
    global _config
    if _config is None or config_path is not None:
        _config = LLMConfig(config_path or "config/llm.yaml")
    return LLMClient(_config.get(task))
