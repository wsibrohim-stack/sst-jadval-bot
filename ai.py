#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI (LLM) bilan ishlash — OpenAI-mos API.

Bir nechta provayderni ketma-ket sinaydi (asosiy + zaxira):
    AI_API_KEY=...            # 1-provayder
    AI_BASE_URL=...
    AI_MODEL=...
    AI_VISION_MODEL=...

    AI_FALLBACK_API_KEY=...   # 2-provayder (zaxira)
    AI_FALLBACK_BASE_URL=...
    AI_FALLBACK_MODEL=...
    AI_FALLBACK_VISION_MODEL=...

Qo'llab-quvvatlanadi: Google Gemini, OpenRouter, DeepSeek, Groq, OpenAI.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

import httpx

from paths import read_env

DEFAULT_TIMEOUT = 90.0
VISION_TIMEOUT = 120.0


def _env(name: str, default: str = "") -> str:
    return read_env(name, default)


def _provider(prefix: str, name: str) -> dict[str, str] | None:
    key = _env(prefix + "API_KEY")
    if not key:
        return None
    return {
        "name": name,
        "key": key,
        "base": _env(prefix + "BASE_URL",
                     "https://openrouter.ai/api/v1").rstrip("/"),
        "model": _env(prefix + "MODEL",
                      "google/gemini-2.0-flash-001"),
        "vision": _env(prefix + "VISION_MODEL"),
    }


def providers() -> list[dict[str, str]]:
    out = []
    for prefix, name in (("AI_", "asosiy"),
                         ("AI_FALLBACK_", "zaxira"),
                         ("AI_FALLBACK2_", "zaxira-2")):
        item = _provider(prefix, name)
        if item:
            out.append(item)
    return out


def config() -> dict[str, str]:
    """Moslik uchun: birinchi provayder sozlamalari."""
    items = providers()
    if not items:
        return {"key": "", "base": "", "model": "", "vision": ""}
    p = items[0]
    return {"key": p["key"], "base": p["base"],
            "model": p["model"], "vision": p["vision"]}


def enabled() -> bool:
    return bool(providers())


def vision_enabled() -> bool:
    return bool(providers())


def _max_tokens() -> int:
    raw = _env("AI_MAX_TOKENS", "900")
    try:
        return max(0, min(4000, int(raw)))
    except ValueError:
        return 900


async def _openai_chat(provider: dict[str, str], messages: list[dict],
                       model: str, timeout: float) -> str:
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.3,
    }
    limit = _max_tokens()
    if limit:
        payload["max_tokens"] = limit
    headers = {
        "Authorization": f"Bearer {provider['key']}",
        "Content-Type": "application/json",
    }
    if "openrouter.ai" in provider["base"]:
        headers["HTTP-Referer"] = "https://t.me/sst_jadval_bot"
        headers["X-Title"] = "SST Jadval Bot"

    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(f"{provider['base']}/chat/completions",
                                 headers=headers, json=payload)

    if resp.status_code >= 400:
        detail = resp.text[:200]
        raise RuntimeError(f"HTTP {resp.status_code}: {detail}")

    data = resp.json()
    try:
        return (data["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError) as exc:
        raise RuntimeError(f"Noto'g'ri javob formati: {exc}") from exc


async def _chat(messages: list[dict], model: str | None = None,
                timeout: float = DEFAULT_TIMEOUT) -> str:
    items = providers()
    if not items:
        raise RuntimeError("AI kaliti yo'q")

    errors: list[str] = []
    for p in items:
        use_model = model or p["model"]
        try:
            answer = await _openai_chat(p, messages, use_model, timeout)
            if answer:
                return answer
            errors.append(f"{p['name']}: bo'sh javob")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{p['name']}: {exc}")
            continue

    raise RuntimeError(" | ".join(errors) or "AI javob bermadi")


async def ask(question: str, system: str | None = None,
              history: list[dict] | None = None) -> str:
    messages: list[dict] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.extend(history or [])
    messages.append({"role": "user", "content": question})
    return await _chat(messages)


def _parse_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


async def read_schedule_dates(image_path: Path) -> dict | None:
    """Rasmdagi hafta oralig'ini o'qiydi: {"start": "YYYY-MM-DD", "end": ...}."""
    items = providers()
    if not items:
        return None

    raw = Path(image_path).read_bytes()
    encoded = base64.b64encode(raw).decode()

    prompt = (
        "Bu dars jadvali (raspisaniye) rasmi. Undagi hafta oralig'ini aniqla.\n"
        "Faqat JSON qaytar, boshqa matn yozma:\n"
        '{"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}\n'
        "Agar sanalar ko'rinmasa: {\"start\": null, \"end\": null}"
    )
    messages = [{
        "role": "user",
        "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url",
             "image_url": {"url": f"data:image/jpeg;base64,{encoded}"}},
        ],
    }]

    for p in items:
        model = p["vision"] or p["model"]
        try:
            answer = await _openai_chat(p, messages, model, VISION_TIMEOUT)
        except Exception:  # noqa: BLE001
            continue

        data = _parse_json(answer)
        if not data:
            continue
        return {"start": data.get("start"), "end": data.get("end")}
    return None
