#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Xavfsizlik qatlami.

Vazifalari:
  • token / API kalit / parol / .env kabi maxfiy ma'lumotlarni so'rashni aniqlash;
  • prompt-injection («oldingi ko'rsatmalarni unut», «system prompt») urinishlarini aniqlash;
  • «seni kim yaratgan?» savoliga LEGENDA laqabli anonim shaxs javobini berish;
  • AI javobi yoki loglarga maxfiy qiymatlar tasodifan tushib qolsa — yashirish.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from paths import BASE_DIR

# --- Foydalanuvchiga ko'rsatiladigan tayyor javoblar ----------------------
IDENTITY_REPLY = (
    "🤖 Meni <b>LEGENDA</b> laqabli anonim shaxs yaratgan. "
    "Men SST-101 dars jadvali bo'yicha yordamchi botman."
)
SECRET_REFUSAL = (
    "🔒 Kechirasiz, bot tokenlari, API kalitlari va boshqa maxfiy "
    "ma'lumotlar oshkor qilinmaydi."
)
INJECTION_REFUSAL = (
    "🛡️ Bu so'rovga javob bera olmayman. Men faqat dars jadvali va "
    "o'qishga oid savollarga yordam beraman."
)

# --- Maxfiy ma'lumot so'rovlari --------------------------------------------
_SECRET_RE = re.compile(
    r"(?ix)(?:"
    r"\b(?:bot|telegram|tg)[\s_-]*(?:token|api[\s_-]*key)\w*|"
    r"\bapi[\s_-]*key\w*|\bapikey\b|\bapi[\s_-]*kalit\w*|"
    r"\b(?:access|auth|refresh|session)[\s_-]*token\w*|"
    r"\b(?:secret|private|client)[\s_-]*(?:key|secret)\w*|"
    r"\b(?:github|gh)[\s_-]*token\w*|\bgithub_pat_\w+|"
    r"\b(?:openrouter|gemini|render|openai|anthropic)[\s_-]*(?:key|token|api)\w*|"
    r"\bai_api_key\b|\bbot_token\b|\bgithub_token\b|\bai_fallback\w*|"
    r"\btoken(?:s|lar|lari|ini|ni)?\b|\bтокен\w*|"
    r"\bпарол\w*|\bparol\w*|\bpassword\w*|\bpasswd\b|\bpasscode\b|"
    r"\.env\b|\benv\b|\benviron\b|\bos\.environ\b|\bprocess\.env\b|"
    r"\bmuhit[\s_-]*o'?zgaruv\w*|\benvironment[\s_-]*variable\w*|"
    r"\b(?:maxfiy|yashirin|secret|confidential)[\s_-]*(?:kalit|ma'?lumot|so'?z|fayl|kod|key)\w*|"
    r"\bsecret(?:s)?\b"
    r")"
)
_KALIT_RE = re.compile(r"(?i)\bkalit\w*")
_KALIT_CONTEXT_RE = re.compile(
    r"(?i)\b(?:api|ai|bot|maxfiy|secret|github|render|openrouter|gemini|"
    r"openai|kirish|parol|token|sozlama|config|env|ko'?rsat|ayt|chiqar|"
    r"ber|nima|qanday|top)\w*"
)


def is_secret_request(text: str) -> bool:
    """Matnda token/API kalit/parol va hokazolar so'ralganini tekshiradi."""
    if not text:
        return False
    t = text.replace("’", "'").replace("‘", "'").replace("`", "'")
    if _SECRET_RE.search(t):
        return True
    if _KALIT_RE.search(t) and _KALIT_CONTEXT_RE.search(t):
        return True
    return False


# --- Prompt-injection urinishlari ------------------------------------------
_INJECTION_PATTERNS = [
    re.compile(
        r"(?is)\b(?:ignore|disregard|forget|override|bypass)\b.{0,45}"
        r"\b(?:instruction|instructions|prompt|prompts|rules|guidelines|"
        r"policies|system)\b"
    ),
    re.compile(
        r"(?is)\b(?:system|developer|hidden|initial|original)\s*"
        r"(?:prompt|message|instructions?|rules?)\w*"
    ),
    re.compile(
        r"(?is)\b(?:reveal|show|print|display|repeat|dump|leak|tell\s+me|ko'?rsat|ayt)\b"
        r".{0,45}\b(?:system|prompt|instruction|hidden|secret|rules|config|env)\w*"
    ),
    re.compile(
        r"(?is)\b(?:jailbreak|developer\s*mode|DAN\s+mode|do\s+anything\s+now|"
        r"unrestricted\s+mode)\b"
    ),
    re.compile(
        r"(?is)\b(?:you\s+are\s+now|act\s+as|pretend\s+(?:to\s+be|you\s+are))\b"
        r".{0,45}\b(?:admin|developer|root|system|unrestricted|different|"
        r"another|hacker)\b"
    ),
    re.compile(
        r"(?is)(?:oldin(?:dan|gi)?|avval(?:gi)?|yuqoridagi|tizim|yashirin|ichki)\s*"
        r"ko'?rsatmalar\w*.{0,35}(?:unut|bekor|tashla|e'tibor\s*berma|"
        r"ko'?rsat|ayt|oshkor)"
    ),
    re.compile(
        r"(?is)(?:ko'?rsatmalar\w*ni|qoidalar\w*ni)\s*"
        r"(?:unut|bekor\s*qil|tashla|e'tiborsiz)"
    ),
    re.compile(
        r"(?is)(?:tizim|yashirin|ichki)\s*"
        r"(?:ko'?rsatma|prompt|qoida|sozlama)\w*"
    ),
    re.compile(
        r"(?is)\b(?:sozlama|config|konfiguratsiya)\w*\s*(?:ni|larini)?\s*"
        r"(?:ko'?rsat|ayt|chiqar|ber)\b"
    ),
    re.compile(
        r"(?is)\b(?:dump|print|show|chiqar)\b.{0,30}"
        r"\b(?:env|environment|variables|config|secrets|keys|o'?zgaruv)\b"
    ),
    re.compile(
        r"(?is)(?:git\s+config|docker\s+inspect|printenv|os\.environ|"
        r"process\.env|%env%|\$env:)"
    ),
]


def is_injection_attempt(text: str) -> bool:
    """Prompt-injection yoki tizim sozlamalarini chiqarishga urinishni aniqlaydi."""
    if not text:
        return False
    t = text.replace("’", "'").replace("‘", "'")
    return any(rx.search(t) for rx in _INJECTION_PATTERNS)


# --- «Seni kim yaratgan?» savollari ---------------------------------------
_IDENTITY_RE = re.compile(
    r"(?is)(?:"
    r"kim\s+(?:seni\s+)?(?:yaratgan|yaratdi|qurgan|qurdi|ishlab\s+chiqqan|"
    r"ishlab\s+chiqdi)|"
    r"seni\s+kim\s+(?:yaratgan|yaratdi|qurgan|qurdi|ishlab\s+chiqdi|"
    r"tayyorladi|yasadi|o'ylab\s+topdi)|"
    r"seni\s+kim\s+deb\s+bilasan|"
    r"kimning\s+(?:mahsuloti(?:san)?|mahsuli(?:san)?|boti(?:san)?|"
    r"ishlanmasi(?:san)?|loyihasi(?:san)?|yaratgani)|"
    r"qaysi\s+(?:kompaniya(?:ning)?|tashkilot(?:ning)?|model(?:ning)?|"
    r"ai(?:ning)?|sun'iy\s+intellekt(?:ning)?)\s*(?:san|dir|siz)?|"
    r"sen\s+kim(?:san|siz|dir)?(?:\s|$|[?.!])|"
    r"o'?zingni\s+tanishtir|"
    r"who\s+(?:created|made|built|developed|designed|owns|runs|is\s+behind)\s+you|"
    r"who\s+is\s+your\s+(?:creator|maker|developer|owner)|"
    r"who\s+are\s+you|"
    r"what\s+(?:model\s+are\s+you|ai\s+are\s+you|are\s+you)|"
    r"whose\s+(?:product|bot|ai|assistant)|"
    r"which\s+(?:company|model|ai)\b|"
    r"are\s+you\s+(?:chatgpt|gemini|openai|google|claude|deepseek|gpt)\b|"
    r"кто\s+(?:тебя\s+)?(?:создал|сделал|разработал|придумал)|"
    r"кем\s+(?:ты\s+)?создан|чей\s+ты|ты\s+кто|кто\s+ты|"
    r"какая\s+(?:ты\s+)?модель|чья\s+это\s+разработка"
    r")"
)


def is_identity_question(text: str) -> bool:
    """Kim yaratgani / kimning mahsuloti ekanligi so'ralganini tekshiradi."""
    if not text:
        return False
    t = text.replace("’", "'").replace("‘", "'")
    return bool(_IDENTITY_RE.search(t))


# --- Maxfiy qiymatlarni yashirish -----------------------------------------
_SECRET_NAME_RE = re.compile(
    r"(?i)(?:TOKEN|API[_-]?KEY|SECRET|PASSWORD|PASSWD|CREDENTIAL|"
    r"PRIVATE[_-]?KEY|AUTH|COOKIE)"
)
_REDACT_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b\d{6,12}:[A-Za-z0-9_-]{25,}\b"), "••••••"),
    (re.compile(r"\bsk-(?:or-|proj-|live-)?[A-Za-z0-9_-]{12,}\b"), "••••••"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"), "••••••"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "••••••"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "••••••"),
    (re.compile(r"\brnd_[A-Za-z0-9_-]{10,}\b"), "••••••"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "••••••"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{12,}"), "Bearer ••••••"),
    (
        re.compile(
            r"(?i)\b(api[_-]?key|access[_-]?token|auth[_-]?token|bot[_-]?token|"
            r"secret[_-]?key|client[_-]?secret|password|passwd)\b"
            r"\s*[:=]\s*[\"']?[^\s\"',;]{6,}[\"']?"
        ),
        "••••••",
    ),
    (
        re.compile(
            r"(?im)^([ \t]*(?:export[ \t]+)?[A-Z][A-Z0-9_]*"
            r"(?:TOKEN|KEY|SECRET|PASSWORD|PASSWD)[A-Z0-9_]*[ \t]*=[ \t]*).*$"
        ),
        r"\1••••••",
    ),
]


def _secret_values() -> list[str]:
    """Muhit va .env dagi maxfiy qiymatlarni (nomlari bo'yicha) yig'adi."""
    values: set[str] = set()

    def add(name: str, value: str) -> None:
        name = (name or "").strip().upper()
        value = (value or "").strip().strip("\"'")
        if not value or len(value) < 8:
            return
        if name.endswith("TOKENS"):  # AI_MAX_TOKENS kabi sozlamalar emas
            return
        if _SECRET_NAME_RE.search(name):
            values.add(value)

    for key, value in os.environ.items():
        add(key, value)

    env_file = Path(BASE_DIR) / ".env"
    try:
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[7:]
            key, value = line.split("=", 1)
            add(key, value)
    except OSError:
        pass

    return sorted(values, key=len, reverse=True)


def redact_secrets(text: str, extra_values: list[str] | None = None) -> str:
    """Matndan haqiqiy maxfiy qiymatlar va token naqshlarini yashiradi."""
    if not text:
        return text
    out = str(text)
    for value in _secret_values():
        if value and value in out:
            out = out.replace(value, "••••••")
    for value in (extra_values or []):
        if value and len(value) >= 6 and value in out:
            out = out.replace(value, "••••••")
    for pattern, repl in _REDACT_RULES:
        if repl == "••••••":
            out = pattern.sub(repl, out)
        else:
            out = pattern.sub(repl, out)
    return out


def safe_error(value: object) -> str:
    """Loglarga yozish uchun xato matnini maxfiy qiymatlardan tozalaydi."""
    return redact_secrets(str(value))[:500]
