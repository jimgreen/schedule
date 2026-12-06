"""DeepSeek API 与 Agent Harness 配置管理（环境变量 + 本地 JSON 持久化，密钥严格脱敏）。"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field

import config as app_config

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-chat"
AVAILABLE_MODELS = [
    {"id": "deepseek-chat", "label": "DeepSeek-V3 (deepseek-chat)", "supports_tools": True, "reasoning": False},
    {"id": "deepseek-reasoner", "label": "DeepSeek-R1 (deepseek-reasoner)", "supports_tools": True, "reasoning": True},
]

CONFIG_PATH = app_config.PROJECT_ROOT / "data" / "ai_config.json"


class AIConfig(BaseModel):
    """AI 助手运行时完整配置（内部使用，切勿直接返回原始 api_key 至前端）。"""

    api_key: str = ""
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    temperature: float = Field(default=0.2, ge=0.0, le=1.5)
    max_steps: int = Field(default=8, ge=1, le=16)
    timeout_seconds: float = Field(default=90.0, ge=10.0, le=300.0)


class AIConfigUpdate(BaseModel):
    """前端更新 DeepSeek 与 Harness 配置的请求载荷。"""

    api_key: str | None = None
    clear_api_key: bool = False
    base_url: str | None = None
    model: str | None = None
    temperature: float | None = Field(default=None, ge=0.0, le=1.5)
    max_steps: int | None = Field(default=None, ge=1, le=16)
    timeout_seconds: float | None = Field(default=None, ge=10.0, le=300.0)


def mask_api_key(key: str) -> str:
    """将 API Key 脱敏为前 4 后 4 字符展示。"""
    cleaned = (key or "").strip()
    if not cleaned:
        return ""
    if len(cleaned) <= 10:
        return "*" * len(cleaned)
    return f"{cleaned[:4]}…{cleaned[-4:]}"


def _read_file_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_ai_config(path: Path = CONFIG_PATH) -> AIConfig:
    """加载配置：本地配置文件优先，未填写的字段回退到环境变量与系统默认值。"""
    file_cfg = _read_file_config(path)
    env_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    env_url = os.environ.get("DEEPSEEK_BASE_URL", "").strip()
    env_model = os.environ.get("DEEPSEEK_MODEL", "").strip()

    api_key = str(file_cfg.get("api_key") or "").strip() or env_key
    base_url = str(file_cfg.get("base_url") or "").strip() or env_url or DEFAULT_BASE_URL
    model = str(file_cfg.get("model") or "").strip() or env_model or DEFAULT_MODEL
    temperature = float(file_cfg.get("temperature", 0.2))
    max_steps = int(file_cfg.get("max_steps", 8))
    timeout_seconds = float(file_cfg.get("timeout_seconds", 90.0))

    return AIConfig(
        api_key=api_key,
        base_url=base_url.rstrip("/"),
        model=model,
        temperature=max(0.0, min(1.5, temperature)),
        max_steps=max(1, min(16, max_steps)),
        timeout_seconds=max(10.0, min(300.0, timeout_seconds)),
    )


def save_ai_config(update: AIConfigUpdate, path: Path = CONFIG_PATH) -> AIConfig:
    """持久化更新配置到 data/ai_config.json（仅覆盖显式传入的字段）。"""
    existing = _read_file_config(path)
    if update.clear_api_key:
        existing["api_key"] = ""
    elif update.api_key is not None and update.api_key.strip():
        existing["api_key"] = update.api_key.strip()

    if update.base_url is not None and update.base_url.strip():
        existing["base_url"] = update.base_url.strip().rstrip("/")
    if update.model is not None and update.model.strip():
        existing["model"] = update.model.strip()
    if update.temperature is not None:
        existing["temperature"] = float(update.temperature)
    if update.max_steps is not None:
        existing["max_steps"] = int(update.max_steps)
    if update.timeout_seconds is not None:
        existing["timeout_seconds"] = float(update.timeout_seconds)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    return load_ai_config(path)


def public_ai_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    """返回供前端展示的脱敏配置摘要。"""
    cfg = load_ai_config(path)
    file_cfg = _read_file_config(path)
    source = "unconfigured"
    if str(file_cfg.get("api_key") or "").strip():
        source = "file"
    elif os.environ.get("DEEPSEEK_API_KEY", "").strip():
        source = "env"

    return {
        "configured": bool(cfg.api_key),
        "key_source": source,
        "api_key_masked": mask_api_key(cfg.api_key),
        "base_url": cfg.base_url,
        "model": cfg.model,
        "temperature": cfg.temperature,
        "max_steps": cfg.max_steps,
        "timeout_seconds": cfg.timeout_seconds,
        "available_models": AVAILABLE_MODELS,
    }


def resolve_chat_endpoint(base_url: str) -> str:
    """规范化 OpenAI 兼容的 Chat Completions URL（兼容带或不带 /v1 后缀）。"""
    clean = (base_url or DEFAULT_BASE_URL).strip().rstrip("/")
    if clean.endswith("/chat/completions"):
        return clean
    if clean.endswith("/v1"):
        return f"{clean}/chat/completions"
    return f"{clean}/v1/chat/completions"


async def test_deepseek_connection(
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    path: Path = CONFIG_PATH,
) -> dict[str, Any]:
    """发起极轻量 1-token 探测，验证 DeepSeek API Key 与网络连通性。"""
    cfg = load_ai_config(path)
    use_key = (api_key or "").strip() or cfg.api_key
    use_url = (base_url or "").strip() or cfg.base_url
    use_model = (model or "").strip() or cfg.model
    if not use_key:
        return {"ok": False, "detail": "尚未配置 DeepSeek API Key"}

    endpoint = resolve_chat_endpoint(use_url)
    payload = {
        "model": use_model,
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 8,
        "stream": False,
    }
    headers = {
        "Authorization": f"Bearer {use_key}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
        if resp.status_code == 200:
            data = resp.json()
            reply = (
                ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            ).strip()
            return {
                "ok": True,
                "model": data.get("model") or use_model,
                "endpoint": endpoint,
                "reply": reply[:60],
            }
        detail = resp.text[:240]
        try:
            err_json = resp.json()
            detail = (err_json.get("error") or {}).get("message") or detail
        except Exception:
            pass
        return {"ok": False, "status_code": resp.status_code, "detail": detail}
    except Exception as exc:
        return {"ok": False, "detail": f"连接失败: {exc}"}
