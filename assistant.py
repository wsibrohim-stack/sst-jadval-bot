#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Yordamchi (assistant) uchun sof funksiyalar: iqtibos, kalkulyator, tarjima."""
from __future__ import annotations

import ast
import math
import random
import re

QUOTES: list[dict[str, str]] = [
    {"text": "Har bir katta muvaffaqiyat kichik qadamlardan boshlanadi.",
     "author": "Dono so'z"},
    {"text": "Bugungi harakatingiz ertangi natijangizdir.", "author": "Anonim"},
    {"text": "Qiyinchiliklar — bu o'sish imkoniyatidir.", "author": "Anonim"},
    {"text": "Orzuingiz uchun kurashing, u sizni kutmoqda.", "author": "Dono so'z"},
    {"text": "Har kuni bir oz yaxshiroq bo'lishga harakat qiling.", "author": "Anonim"},
    {"text": "Muvaffaqiyat — bu tayyorlanish va imkoniyatning uchrashuvidir.",
     "author": "Seneca"},
    {"text": "Eng katta to'siq — bu o'zingizning qo'rquvingiz.", "author": "Anonim"},
    {"text": "Bugun qilingan ish ertaga qilingan ishdan yaxshiroq.",
     "author": "Benjamin Franklin"},
    {"text": "Bilim — bu kuch, lekin amaliyot — bu kalit.", "author": "Anonim"},
    {"text": "Har bir xato — bu yangi saboq.", "author": "Dono so'z"},
    {"text": "Sabr qiling, mehnat qiling, natija albatta bo'ladi.", "author": "Anonim"},
    {"text": "Hayotda eng muhimi — to'xtamaslikdir.", "author": "Confucius"},
    {"text": "O'zingizga ishoning, boshqa hamma narsadan muhimroq.", "author": "Anonim"},
    {"text": "Yaxshi odamlar yaxshi ishlar qiladi, yaxshi ishlar yaxshi odamlarni yaratadi.",
     "author": "Dono so'z"},
    {"text": "Qilgan ishingiz sizning shaxsiyatingizdir.", "author": "Anonim"},
]

LANG_NAMES = {"uz": "O'zbekcha", "en": "Inglizcha", "ru": "Ruscha"}

_LANG_ALIASES = {
    "uz": "uz", "uzb": "uz", "uzbek": "uz", "uzbekcha": "uz",
    "o'zbekcha": "uz", "ozbekcha": "uz", "o‘zbekcha": "uz",
    "en": "en", "eng": "en", "english": "en", "inglizcha": "en",
    "ru": "ru", "rus": "ru", "russian": "ru", "ruscha": "ru",
    "русский": "ru",
}

TRANSLATIONS: dict[str, dict[str, str]] = {
    "salom": {"en": "hello", "ru": "привет"},
    "rahmat": {"en": "thank you", "ru": "спасибо"},
    "ha": {"en": "yes", "ru": "да"},
    "yoq": {"en": "no", "ru": "нет"},
    "yo'q": {"en": "no", "ru": "нет"},
    "xayr": {"en": "goodbye", "ru": "до свидания"},
    "iltimos": {"en": "please", "ru": "пожалуйста"},
    "kechirasiz": {"en": "sorry", "ru": "извините"},
    "hello": {"uz": "salom", "ru": "привет"},
    "thank you": {"uz": "rahmat", "ru": "спасибо"},
    "yes": {"uz": "ha", "ru": "да"},
    "no": {"uz": "yo'q", "ru": "нет"},
    "goodbye": {"uz": "xayr", "ru": "до свидания"},
    "please": {"uz": "iltimos", "ru": "пожалуйста"},
    "sorry": {"uz": "kechirasiz", "ru": "извините"},
    "привет": {"uz": "salom", "en": "hello"},
    "спасибо": {"uz": "rahmat", "en": "thank you"},
    "да": {"uz": "ha", "en": "yes"},
    "нет": {"uz": "yo'q", "en": "no"},
    "до свидания": {"uz": "xayr", "en": "goodbye"},
    "пожалуйста": {"uz": "iltimos", "en": "please"},
    "извините": {"uz": "kechirasiz", "en": "sorry"},
}


def random_quote() -> dict[str, str]:
    return random.choice(QUOTES)


def normalize_lang(value: str) -> str | None:
    raw = (value or "").strip().lower()
    return _LANG_ALIASES.get(raw)


def translate_phrase(text: str, lang: str) -> str | None:
    entry = TRANSLATIONS.get(str(text).strip().lower())
    if entry and entry.get(lang):
        return entry[lang]
    return None


# --------------------------------------------------------------------------
# Xavfsiz kalkulyator
# --------------------------------------------------------------------------
_MAX_EXPR_LEN = 120
_MAX_ABS = 1e18


def _eval_node(node: ast.AST):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Noto'g'ri ifoda")
        return node.value
    if isinstance(node, ast.UnaryOp):
        value = _eval_node(node.operand)
        if isinstance(node.op, ast.UAdd):
            return +value
        if isinstance(node.op, ast.USub):
            return -value
        raise ValueError("Noto'g'ri amal")
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        op = node.op
        if isinstance(op, ast.Add):
            result = left + right
        elif isinstance(op, ast.Sub):
            result = left - right
        elif isinstance(op, ast.Mult):
            result = left * right
        elif isinstance(op, (ast.Div, ast.Mod, ast.FloorDiv)):
            if right == 0:
                raise ValueError("Nolga bo'lish mumkin emas")
            if isinstance(op, ast.Div):
                result = left / right
            elif isinstance(op, ast.Mod):
                result = left % right
            else:
                result = left // right
        elif isinstance(op, ast.Pow):
            if abs(right) > 100 or abs(left) > 1e9:
                raise ValueError("Daraja juda katta")
            result = left ** right
        else:
            raise ValueError("Noto'g'ri amal")
        if isinstance(result, complex) or not math.isfinite(float(result)):
            raise ValueError("Natija juda katta")
        if abs(float(result)) > _MAX_ABS:
            raise ValueError("Natija juda katta")
        return result
    raise ValueError("Noto'g'ri ifoda")


def evaluate_expression(raw: str):
    expr = str(raw or "").strip()
    expr = (expr.replace("×", "*").replace("÷", "/")
            .replace("−", "-").replace("—", "-").replace("^", "**"))
    expr = re.sub(r"\s+", "", expr)
    if not expr or len(expr) > _MAX_EXPR_LEN:
        raise ValueError("Noto'g'ri ifoda")
    if not re.fullmatch(r"[0-9+\-*/%().]+", expr):
        raise ValueError("Faqat raqam va + - * / % ( ) ishlatiladi")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Ifodani tekshirib ko'ring") from exc
    result = _eval_node(tree)
    if isinstance(result, complex) or not math.isfinite(float(result)):
        raise ValueError("Natija juda katta")
    if isinstance(result, float):
        if result.is_integer():
            return int(result)
        return round(result, 10)
    return result
