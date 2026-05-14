import os
from unittest.mock import patch, MagicMock
from app.services.llm import LLMConfig, LLMClient, get_llm

YAML = """\
default: deepseek
providers:
  deepseek:
    base_url: https://api.deepseek.com/v1
    api_key_env: DEEPSEEK_API_KEY
    model: deepseek-chat
  glm:
    base_url: https://open.bigmodel.cn/api/paas/v4
    api_key_env: ZHIPU_API_KEY
    model: glm-4-flash
routing:
  event_classification: glm
"""

def _write_yaml(tmp_path):
    p = tmp_path / "llm.yaml"
    p.write_text(YAML, encoding="utf-8")
    return str(p)

def test_routing_picks_glm_for_classification(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.setenv("ZHIPU_API_KEY", "zk")
    cfg = LLMConfig(_write_yaml(tmp_path))
    assert cfg.get("event_classification").name == "glm"
    assert cfg.get("unknown_task").name == "deepseek"
    assert cfg.get(None).name == "deepseek"

def test_fallback_when_key_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    monkeypatch.delenv("ZHIPU_API_KEY", raising=False)
    cfg = LLMConfig(_write_yaml(tmp_path))
    # routing wants glm but no key — should fall back to default deepseek
    assert cfg.get("event_classification").name == "deepseek"

def test_chat_invokes_openai_sdk(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dk")
    cfg = LLMConfig(_write_yaml(tmp_path))
    client = LLMClient(cfg.get(None))
    fake_resp = MagicMock()
    fake_resp.choices = [MagicMock(message=MagicMock(content='{"ok":true}'))]
    with patch.object(client._client.chat.completions, "create", return_value=fake_resp) as m:
        out = client.chat([{"role": "user", "content": "hi"}], json_mode=True)
        assert out == '{"ok":true}'
        kwargs = m.call_args.kwargs
        assert kwargs["model"] == "deepseek-chat"
        assert kwargs["response_format"] == {"type": "json_object"}
