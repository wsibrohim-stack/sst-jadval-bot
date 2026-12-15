#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bulut uchun ma'lumot saqlash: `data` tarmog'i GitHub'da.

Render'ning bepul tarifida doimiy disk yo'q — uyqdan uyg'onganda fayllar
noldan boshlanadi. Shuning uchun `schedule.json`, `reminders.json` va
`state.json` GitHub'dagi `data` tarmog'iga saqlanadi va startda qaytariladi.

Yoqish uchun muhit o'zgaruvchilari:
    GITHUB_TOKEN=...        (repo'ga yozish huquqi bilan)
    GITHUB_REPO=user/repo
    GITHUB_DATA_BRANCH=data (ixtiyoriy)

Lokal ishlashda hech narsa o'zgarmaydi — token bo'lmasa modul jim turadi.
"""
from __future__ import annotations

import base64
import json
import logging
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from paths import DATA_DIR

log = logging.getLogger("dars-bot")

TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
REPO = os.getenv("GITHUB_REPO", "").strip()
BRANCH = os.getenv("GITHUB_DATA_BRANCH", "data").strip() or "data"
FILES = ("schedule.json", "reminders.json", "state.json")
INTERVAL = 20

STATE_LOCK = threading.Lock()
_last_push: dict[str, float] = {}
_found: set[str] = set()


def enabled() -> bool:
    return bool(TOKEN and REPO)


def _api(method: str, path: str, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        "https://api.github.com" + path,
        data=data,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "sst-jadval-bot",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode()
            return resp.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as exc:
        body = exc.read().decode()
        try:
            return exc.code, json.loads(body)
        except Exception:  # noqa: BLE001
            return exc.code, {}


def _remote(name: str):
    status, data = _api("GET", f"/repos/{REPO}/contents/{name}?ref={BRANCH}")
    if status != 200 or "content" not in data:
        return None, None
    raw = base64.b64decode(data["content"]).decode("utf-8")
    return raw, data.get("sha")


def _ensure_branch() -> bool:
    """`data` tarmog'i bo'lmasa — asosiy tarmoqdan yaratadi."""
    status, _ = _api("GET", f"/repos/{REPO}/branches/{BRANCH}")
    if status == 200:
        return True
    status, info = _api("GET", f"/repos/{REPO}")
    base = (info or {}).get("default_branch") or "main"
    status, ref = _api("GET", f"/repos/{REPO}/git/ref/heads/{base}")
    sha = (ref or {}).get("object", {}).get("sha")
    if not sha:
        log.warning("GitHub: asosiy tarmoq sha topilmadi")
        return False
    status, _ = _api("POST", f"/repos/{REPO}/git/refs",
                     {"ref": f"refs/heads/{BRANCH}", "sha": sha})
    if status in (200, 201):
        log.info("GitHub: `%s` tarmog'i yaratildi", BRANCH)
        return True
    log.warning("GitHub: `%s` tarmog'i yaratilmadi (HTTP %s)", BRANCH, status)
    return False


def pull() -> int:
    """GitHub'dagi oxirgi nusxalarni DATA_DIR'ga yozadi."""
    if not enabled():
        return 0
    ok = 0
    for name in FILES:
        try:
            raw, _sha = _remote(name)
        except Exception as exc:  # noqa: BLE001
            log.warning("GitHub'dan %s olinmadi: %s", name, exc)
            continue
        if raw is None:
            continue
        try:
            json.loads(raw)  # buzilgan bo'lsa yozmaymiz
        except json.JSONDecodeError:
            continue
        target = DATA_DIR / name
        target.write_text(raw, encoding="utf-8")
        _last_push[name] = target.stat().st_mtime
        _found.add(name)
        ok += 1
    if ok:
        log.info("GitHub'dan tiklandi: %s ta fayl", ok)
    return ok


def push(name: str) -> bool:
    """Bitta faylni GitHub'ga yozadi."""
    if not enabled():
        return False
    path: Path = DATA_DIR / name
    try:
        content = path.read_text(encoding="utf-8")
        json.loads(content)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return False

    with STATE_LOCK:
        _ensure_branch()
        _status, remote = _api("GET", f"/repos/{REPO}/contents/{name}?ref={BRANCH}")
        payload = {
            "message": f"data: {name} yangilandi",
            "content": base64.b64encode(content.encode("utf-8")).decode(),
            "branch": BRANCH,
        }
        if isinstance(remote, dict) and remote.get("sha"):
            payload["sha"] = remote["sha"]
        status, _body = _api("PUT", f"/repos/{REPO}/contents/{name}", payload)
        if status in (200, 201):
            try:
                _last_push[name] = path.stat().st_mtime
            except OSError:
                pass
            return True
        log.warning("GitHub'ga %s yozilmadi (HTTP %s)", name, status)
        return False


def _watch() -> None:
    while True:
        try:
            for name in FILES:
                path = DATA_DIR / name
                try:
                    mtime = path.stat().st_mtime
                except OSError:
                    continue
                if mtime > _last_push.get(name, 0):
                    push(name)
        except Exception as exc:  # noqa: BLE001
            log.debug("sync xatosi: %s", exc)
        time.sleep(INTERVAL)


def bootstrap() -> None:
    """Startda: tiklash + fonda sinxronlash."""
    if not enabled():
        return
    pull()
    _ensure_branch()
    # GitHub'da hali yo'q fayllarni mahalliy nusxadan yuklaymiz
    for name in FILES:
        if name in _found:
            continue
        if (DATA_DIR / name).exists() and push(name):
            log.info("GitHub'ga yuklandi: %s", name)
    threading.Thread(target=_watch, name="gh-sync", daemon=True).start()
    log.info("GitHub saqlash yoqildi: %s (%s)", REPO, BRANCH)
