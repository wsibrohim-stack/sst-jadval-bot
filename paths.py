#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fayl yo'llari.

Lokal ishlashda hamma fayl shu papkada.
Cloud (Railway/Render/Fly) uchun `DATA_DIR` muhit o'zgaruvchisini
doimiy diskka (volume) ko'rsatish mumkin — masalan: DATA_DIR=/data
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR))).expanduser().resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)


def _seed(name: str) -> Path:
    """Doimiy diskda fayl bo'lmasa — koddagi nusxadan ko'chiradi."""
    target = DATA_DIR / name
    source = BASE_DIR / name
    try:
        if (not target.exists() and source.exists()
                and source.resolve() != target.resolve()):
            shutil.copy2(source, target)
    except OSError:
        pass
    return target


SCHEDULE_FILE = _seed("schedule.json")
STATE_FILE = DATA_DIR / "state.json"
REMINDERS_FILE = DATA_DIR / "reminders.json"
LOG_FILE = DATA_DIR / "bot.log"
WEEK_IMAGE = DATA_DIR / "week.png"
INCOMING_DIR = DATA_DIR / "incoming"


def read_env(name: str, default: str = "") -> str:
    """Avval muhit o'zgaruvchisi, keyin `.env` fayli."""
    value = os.getenv(name)
    if value:
        return value.strip()

    env_file = BASE_DIR / ".env"
    try:
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip("\"'")
    except OSError:
        pass
    return default
