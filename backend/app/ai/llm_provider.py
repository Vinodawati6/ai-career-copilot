import json
import logging
import re
from dataclasses import dataclass
from typing import AsyncGenerator, Dict, List, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import UserAISettings

logger = logging.getLogger(__name__)


@dataclass
class LLMResult:
    content: str
    parsed_json: Optional[dict]
    provider_used: str
    model_used: str
    tokens_used: int
    is_demo_mode: bool
    fallback_reason: Optional[str] = None


def extract_json_from_text(text: str) -> Optional[dict]:
    """Robustly extracts a JSON object from LLM output (handles markdown code fences)."""
    if not text:
        return None
    cleaned = text.strip()
    # Strip markdown ```json ... ``` blocks
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    else:
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            cleaned = cleaned[first_brace : last_brace + 1]
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


class LLMProviderManager:
    """
    Unified multi-provider LLM client supporting:
    - Google Gemini API
    - OpenAI / OpenAI-compatible APIs (OpenRouter, Groq, Ollama, vLLM)
    - Automatic provider fallback + deterministic NLP-backed Demo Mode when no API key is configured.
    """

    def resolve_config(self, user_settings: Optional[UserAISettings] = None) -> Dict[str, str]:
        global_cfg = get_settings()
        preferred = (
            user_settings.preferred_provider
            if user_settings and user_settings.preferred_provider
            else global_cfg.LLM_PROVIDER
        )
        gemini_key = (
            user_settings.gemini_api_key.strip()
            if user_settings and user_settings.gemini_api_key
            else global_cfg.GEMINI_API_KEY.strip()
        )
        gemini_model = (
            user_settings.gemini_model.strip()
            if user_settings and user_settings.gemini_model
            else global_cfg.GEMINI_MODEL
        )
        openai_key = (
            user_settings.openai_api_key.strip()
            if user_settings and user_settings.openai_api_key
            else global_cfg.OPENAI_API_KEY.strip()
        )
        openai_base_url = (
            user_settings.openai_base_url.strip()
            if user_settings and user_settings.openai_base_url
            else global_cfg.OPENAI_BASE_URL
        )
        openai_model = (
            user_settings.openai_model.strip()
            if user_settings and user_settings.openai_model
            else global_cfg.OPENAI_MODEL
        )

        return {
            "preferred": preferred,
            "gemini_key": gemini_key,
            "gemini_model": gemini_model,
            "openai_key": openai_key,
            "openai_base_url": openai_base_url.rstrip("/"),
            "openai_model": openai_model,
        }

    def get_active_provider_name(self, user_settings: Optional[UserAISettings] = None) -> str:
        cfg = self.resolve_config(user_settings)
        pref = cfg["preferred"]
        if pref == "demo":
            return "demo"
        if pref == "gemini":
            return "gemini" if cfg["gemini_key"] else "demo"
        if pref == "openai":
            return "openai" if cfg["openai_key"] else "demo"
        # auto
        if cfg["gemini_key"]:
            return "gemini"
        if cfg["openai_key"]:
            return "openai"
        return "demo"

    def _call_gemini(
        self,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        expect_json: bool = False,
        temperature: float = 0.3,
    ) -> Tuple[str, int]:
        settings = get_settings()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        generation_config: Dict[str, object] = {"temperature": temperature}
        if expect_json:
            generation_config["responseMimeType"] = "application/json"

        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": generation_config,
        }
        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(url, params={"key": api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates", [])
        text = ""
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts)
        usage = data.get("usageMetadata", {})
        tokens = int(usage.get("totalTokenCount", 0) or 0)
        return text, tokens

    def _call_openai_compatible(
        self,
        api_key: str,
        base_url: str,
        model: str,
        messages: List[Dict[str, str]],
        expect_json: bool = False,
        temperature: float = 0.3,
    ) -> Tuple[str, int]:
        settings = get_settings()
        url = f"{base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload: Dict[str, object] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if expect_json:
            payload["response_format"] = {"type": "json_object"}

        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        text = data["choices"][0]["message"]["content"]
        tokens = int(data.get("usage", {}).get("total_tokens", 0) or 0)
        return text, tokens

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        user_settings: Optional[UserAISettings] = None,
        db: Optional[Session] = None,
        expect_json: bool = False,
        temperature: float = 0.3,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Optional[LLMResult]:
        """
        Attempts configured LLM provider(s) with automatic fallback.
        Returns None when in Demo Mode or if all live providers fail (caller uses deterministic NLP demo fallback).
        """
        cfg = self.resolve_config(user_settings)
        pref = cfg["preferred"]
        if pref == "demo":
            return None

        order: List[str] = []
        if pref == "gemini":
            if cfg["gemini_key"]:
                order.append("gemini")
            if cfg["openai_key"]:
                order.append("openai")
        elif pref == "openai":
            if cfg["openai_key"]:
                order.append("openai")
            if cfg["gemini_key"]:
                order.append("gemini")
        else:  # auto
            if cfg["gemini_key"]:
                order.append("gemini")
            if cfg["openai_key"]:
                order.append("openai")

        if not order:
            return None

        last_error: Optional[str] = None
        for provider in order:
            try:
                if provider == "gemini":
                    combined_user = user_prompt
                    if history:
                        hist_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history[-8:])
                        combined_user = f"Conversation History:\n{hist_text}\n\nCurrent Request:\n{user_prompt}"
                    text, tokens = self._call_gemini(
                        api_key=cfg["gemini_key"],
                        model=cfg["gemini_model"],
                        system_prompt=system_prompt,
                        user_prompt=combined_user,
                        expect_json=expect_json,
                        temperature=temperature,
                    )
                    model_used = cfg["gemini_model"]
                else:
                    msgs = [{"role": "system", "content": system_prompt}]
                    if history:
                        msgs.extend(history[-10:])
                    msgs.append({"role": "user", "content": user_prompt})
                    text, tokens = self._call_openai_compatible(
                        api_key=cfg["openai_key"],
                        base_url=cfg["openai_base_url"],
                        model=cfg["openai_model"],
                        messages=msgs,
                        expect_json=expect_json,
                        temperature=temperature,
                    )
                    model_used = cfg["openai_model"]

                parsed = extract_json_from_text(text) if expect_json else None
                if expect_json and parsed is None:
                    last_error = f"{provider} returned non-JSON output"
                    logger.warning(last_error)
                    continue

                if db is not None and user_settings is not None and tokens > 0:
                    user_settings.total_tokens_used = (user_settings.total_tokens_used or 0) + tokens
                    db.add(user_settings)
                    db.flush()

                return LLMResult(
                    content=text,
                    parsed_json=parsed,
                    provider_used=provider,
                    model_used=model_used,
                    tokens_used=tokens,
                    is_demo_mode=False,
                    fallback_reason=last_error,
                )
            except Exception as exc:
                last_error = f"{provider} error: {exc}"
                logger.warning("LLM provider %s failed: %s", provider, exc)
                continue

        return None

    async def stream_chat(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        user_settings: Optional[UserAISettings] = None,
    ) -> AsyncGenerator[Tuple[str, str], None]:
        """
        Yields (event_type, chunk_text) tuples for SSE streaming.
        Supports live streaming from OpenAI-compatible or Gemini SSE, with clean fallback.
        """
        cfg = self.resolve_config(user_settings)
        active = self.get_active_provider_name(user_settings)
        settings = get_settings()

        if active == "openai" and cfg["openai_key"]:
            try:
                url = f"{cfg['openai_base_url']}/chat/completions"
                headers = {
                    "Authorization": f"Bearer {cfg['openai_key']}",
                    "Content-Type": "application/json",
                }
                payload = {
                    "model": cfg["openai_model"],
                    "messages": [{"role": "system", "content": system_prompt}] + messages[-12:],
                    "temperature": 0.4,
                    "stream": True,
                }
                async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                    async with client.stream("POST", url, headers=headers, json=payload) as resp:
                        resp.raise_for_status()
                        async for line in resp.aiter_lines():
                            if not line.startswith("data: "):
                                continue
                            raw = line[6:].strip()
                            if raw == "[DONE]":
                                break
                            try:
                                chunk = json.loads(raw)
                                delta = chunk["choices"][0]["delta"].get("content", "")
                                if delta:
                                    yield ("delta", delta)
                            except Exception:
                                continue
                yield ("provider", f"openai:{cfg['openai_model']}")
                return
            except Exception as exc:
                logger.warning("OpenAI streaming failed, falling back: %s", exc)

        if active == "gemini" and cfg["gemini_key"]:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['gemini_model']}:streamGenerateContent"
                contents = [
                    {
                        "role": "user" if m["role"] == "user" else "model",
                        "parts": [{"text": m["content"]}],
                    }
                    for m in messages[-12:]
                ]
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": contents,
                    "generationConfig": {"temperature": 0.4},
                }
                async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                    async with client.stream(
                        "POST",
                        url,
                        params={"key": cfg["gemini_key"], "alt": "sse"},
                        json=payload,
                    ) as resp:
                        resp.raise_for_status()
                        async for line in resp.aiter_lines():
                            if not line.startswith("data: "):
                                continue
                            raw = line[6:].strip()
                            try:
                                chunk = json.loads(raw)
                                parts = chunk.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                                text = "".join(p.get("text", "") for p in parts)
                                if text:
                                    yield ("delta", text)
                            except Exception:
                                continue
                yield ("provider", f"gemini:{cfg['gemini_model']}")
                return
            except Exception as exc:
                logger.warning("Gemini streaming failed, falling back: %s", exc)

        yield ("fallback", "")

    def test_connection(self, provider: str, user_settings: Optional[UserAISettings] = None) -> Dict[str, object]:
        cfg = self.resolve_config(user_settings)
        if provider == "gemini":
            if not cfg["gemini_key"]:
                return {"ok": False, "provider": "gemini", "message": "No Gemini API key configured."}
            try:
                text, tokens = self._call_gemini(
                    cfg["gemini_key"],
                    cfg["gemini_model"],
                    "Reply with OK.",
                    "Health check",
                    expect_json=False,
                    temperature=0.0,
                )
                return {
                    "ok": True,
                    "provider": "gemini",
                    "model": cfg["gemini_model"],
                    "tokens_used": tokens,
                    "message": f"Connected to Gemini ({cfg['gemini_model']}): {text[:60]}",
                }
            except Exception as exc:
                return {"ok": False, "provider": "gemini", "message": f"Gemini connection failed: {exc}"}

        if provider == "openai":
            if not cfg["openai_key"]:
                return {"ok": False, "provider": "openai", "message": "No OpenAI-compatible API key configured."}
            try:
                text, tokens = self._call_openai_compatible(
                    cfg["openai_key"],
                    cfg["openai_base_url"],
                    cfg["openai_model"],
                    [{"role": "system", "content": "Reply with OK."}, {"role": "user", "content": "Health check"}],
                    expect_json=False,
                    temperature=0.0,
                )
                return {
                    "ok": True,
                    "provider": "openai",
                    "model": cfg["openai_model"],
                    "tokens_used": tokens,
                    "message": f"Connected to {cfg['openai_model']}: {text[:60]}",
                }
            except Exception as exc:
                return {"ok": False, "provider": "openai", "message": f"OpenAI-compatible connection failed: {exc}"}

        return {
            "ok": True,
            "provider": "demo",
            "message": "Deterministic NLP Demo Mode is active (no external API key required).",
        }


llm_manager = LLMProviderManager()
