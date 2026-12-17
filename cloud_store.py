#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bulut uchun ma'lumot saqlash.

Ikki kanal ishlatiladi:

1) **Telegram pinli zaxira (asosiy)** — hech qanday tashqi hisob talab
   qilmaydi. `schedule.json`, `reminders.json`, `state.json` bitta
   `sst_backup.json` hujjati bo'lib egasining chatiga yuboriladi va
   pinlanadi. Bot qayta ishga tushganda `getChat` -> `pinned_message`
   orqali o'sha hujjat qaytarib olinadi.
   Muhit: `SST_DATA_CHAT_ID` (yoki `OWNER_CHAT_ID`), `BOT_TOKEN`.

2) **GitHub `data` tarmog'i (ixtiyoriy nusxa)** — `GITHUB_TOKEN` va
   `GITHUB_REPO` bo'lsa ishlaydi. Kirish yopilsa (401/403) 15 daqiqaga
   to'xtaydi, loglarni bo'g'ib tashlamaydi.
   Muhit: `GITHUB_TOKEN`, `GITHUB_REPO`, `GITHUB_DATA_BRANCH=data`.

Lokal ishlashda ikkala kanal ham sozlanmagan bo'lsa modul jim turadi.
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
from datetime import datetime
from pathlib import Path

from paths import DATA_DIR, read_env

log = logging.getLogger("dars-bot")

TOKEN = read_env("GITHUB_TOKEN")
REPO = read_env("GITHUB_REPO")
BRANCH = read_env("GITHUB_DATA_BRANCH", "data") or "data"
FILES = ("schedule.json", "reminders.json", "state.json")
INTERVAL = 20

BOT_TOKEN = read_env("BOT_TOKEN")
TG_CHAT = (read_env("SST_DATA_CHAT_ID") or read_env("OWNER_CHAT_ID")).strip()
TG_NAME = "sst_backup.json"
TG_CAPTION = (
    "🔒 <b>Bot ma'lumotlari zaxirasi</b>\n"
    "<i>O'chirmang — eslatmalar va jadval shu fayldan tiklanadi.</i>"
)

GH_BACKOFF = 15 * 60
TG_BACKOFF = 60
LOG_EVERY = 300

STATE_LOCK = threading.Lock()
_last_push: dict[str, float] = {}      # GitHub'ga oxirgi yozilgan mtime
_last_saved: dict[str, float] = {}     # biror kanalga oxirgi saqlangan mtime
_found: set[str] = set()
_tg_pinned_id: int | None = None
_gh_backoff_until = 0.0
_gh_log_at = 0.0
_tg_backoff_until = 0.0
_tg_log_at = 0.0


# --------------------------------------------------------------------------
# Umumiy
# --------------------------------------------------------------------------
def enabled() -> bool:
    """GitHub sinxronizatsiyasi yoqilganmi."""
    return bool(TOKEN and REPO)


def tg_enabled() -> bool:
    """Telegram pinli zaxira yoqilganmi."""
    return bool(BOT_TOKEN and TG_CHAT)


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _mark_saved(name: str) -> None:
    _last_saved[name] = _mtime(DATA_DIR / name)


# --------------------------------------------------------------------------
# GitHub
# --------------------------------------------------------------------------
def _gh_blocked() -> bool:
    return time.time() < _gh_backoff_until


def _note_gh_failure(status: int) -> None:
    global _gh_backoff_until, _gh_log_at
    if status not in (401, 403):
        return
    _gh_backoff_until = time.time() + GH_BACKOFF
    now = time.time()
    if now - _gh_log_at > LOG_EVERY:
        _gh_log_at = now
        if status == 403:
            log.warning(
                "GitHub: kirish taqiqlangan (hisob to'xtatilgan yoki token "
                "yaroqsiz) — sinxronizatsiya 15 daqiqaga to'xtatildi")
        else:
            log.warning(
                "GitHub: token qabul qilinmadi (HTTP 401) — sinxronizatsiya "
                "15 daqiqaga to'xtatildi")


def _api(method: str, path: str, payload=None):
    if _gh_blocked():
        return 0, {}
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
        if exc.code in (401, 403):
            _note_gh_failure(exc.code)
        try:
            return exc.code, json.loads(body)
        except Exception:  # noqa: BLE001
            return exc.code, {}
    except Exception as exc:  # noqa: BLE001
        log.debug("GitHub API xatosi: %s", exc)
        return 0, {}


def _remote(name: str):
    if _gh_blocked():
        return None, None
    status, data = _api("GET", f"/repos/{REPO}/contents/{name}?ref={BRANCH}")
    if status != 200 or "content" not in data:
        return None, None
    raw = base64.b64decode(data["content"]).decode("utf-8")
    return raw, data.get("sha")


def _ensure_branch() -> bool:
    """`data` tarmog'i bo'lmasa — asosiy tarmoqdan yaratadi."""
    if _gh_blocked():
        return False
    status, _ = _api("GET", f"/repos/{REPO}/branches/{BRANCH}")
    if status == 200:
        return True
    if _gh_blocked():
        return False
    status, info = _api("GET", f"/repos/{REPO}")
    base = (info or {}).get("default_branch") or "main"
    status, ref = _api("GET", f"/repos/{REPO}/git/ref/heads/{base}")
    sha = (ref or {}).get("object", {}).get("sha")
    if not sha:
        if not _gh_blocked():
            log.warning("GitHub: asosiy tarmoq sha topilmadi")
        return False
    status, _ = _api("POST", f"/repos/{REPO}/git/refs",
                     {"ref": f"refs/heads/{BRANCH}", "sha": sha})
    if status in (200, 201):
        log.info("GitHub: `%s` tarmog'i yaratildi", BRANCH)
        return True
    if not _gh_blocked():
        log.warning("GitHub: `%s` tarmog'i yaratilmadi (HTTP %s)", BRANCH, status)
    return False


def pull() -> int:
    """GitHub'dagi oxirgi nusxalarni DATA_DIR'ga yozadi."""
    if not enabled() or _gh_blocked():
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
        _last_push[name] = _mtime(target)
        _last_saved[name] = _mtime(target)
        _found.add(name)
        ok += 1
    if ok:
        log.info("GitHub'dan tiklandi: %s ta fayl", ok)
    return ok


def push(name: str) -> bool:
    """Bitta faylni GitHub'ga yozadi."""
    if not enabled() or _gh_blocked():
        return False
    path: Path = DATA_DIR / name
    try:
        content = path.read_text(encoding="utf-8")
        json.loads(content)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return False

    with STATE_LOCK:
        if _gh_blocked():
            return False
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
            _last_push[name] = _mtime(path)
            return True
        if not _gh_blocked():
            log.warning("GitHub'ga %s yozilmadi (HTTP %s)", name, status)
        return False


# --------------------------------------------------------------------------
# Telegram pinli zaxira
# --------------------------------------------------------------------------
def _tg_api(method: str, payload: dict | None = None, timeout: int = 30):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode() or "{}")
        except Exception:  # noqa: BLE001
            return exc.code, {}
    except Exception as exc:  # noqa: BLE001
        log.debug("Telegram API xatosi (%s): %s", method, exc)
        return 0, {}


def _tg_upload(blob: bytes):
    """`sendDocument` — multipart/form-data orqali."""
    boundary = "----sst" + os.urandom(8).hex()
    parts: list[bytes] = []
    fields = {
        "chat_id": str(TG_CHAT),
        "caption": TG_CAPTION,
        "parse_mode": "HTML",
        "disable_notification": "true",
    }
    for key, value in fields.items():
        parts.append(
            (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\""
             f"\r\n\r\n{value}\r\n").encode("utf-8"))
    parts.append(
        (f"--{boundary}\r\nContent-Disposition: form-data; name=\"document\"; "
         f"filename=\"{TG_NAME}\"\r\nContent-Type: application/json\r\n\r\n")
        .encode("utf-8") + blob + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode() or "{}")
        except Exception:  # noqa: BLE001
            return exc.code, {}
    except Exception as exc:  # noqa: BLE001
        log.debug("Telegram sendDocument xatosi: %s", exc)
        return 0, {}


def _tg_log_error(status: int, body) -> None:
    global _tg_backoff_until, _tg_log_at
    _tg_backoff_until = time.time() + TG_BACKOFF
    now = time.time()
    if now - _tg_log_at > LOG_EVERY:
        _tg_log_at = now
        log.warning("Telegram zaxira yozilmadi (HTTP %s): %s",
                    status, str(body)[:180])


def tg_push() -> bool:
    """Uchala JSON faylni bitta hujjat qilib chatga yuboradi va pinlaydi."""
    global _tg_pinned_id
    if not tg_enabled() or time.time() < _tg_backoff_until:
        return False
    combined: dict = {
        "saved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    for name in FILES:
        key = name.removesuffix(".json")
        path = DATA_DIR / name
        try:
            combined[key] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            combined[key] = None
    blob = json.dumps(combined, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    status, body = _tg_upload(blob)
    result = body.get("result") if isinstance(body, dict) else None
    if status != 200 or not isinstance(result, dict) or "message_id" not in result:
        _tg_log_error(status, body)
        return False

    new_id = int(result["message_id"])
    _tg_api("pinChatMessage", {"chat_id": TG_CHAT, "message_id": new_id,
                               "disable_notification": True})
    old_id = _tg_pinned_id
    _tg_pinned_id = new_id
    if old_id and old_id != new_id:
        _tg_api("deleteMessage", {"chat_id": TG_CHAT, "message_id": old_id})
    return True


def tg_pull() -> int | None:
    """Pinlangan zaxira hujjatidan fayllarni tiklaydi.

    Qaytaradi: fayl soni (>=0); xato bo'lsa `None`.
    """
    global _tg_pinned_id
    if not tg_enabled():
        return None
    status, body = _tg_api("getChat", {"chat_id": TG_CHAT})
    if status != 200 or not isinstance(body, dict) or not body.get("ok"):
        log.debug("Telegram zaxiradan chat olinmadi (HTTP %s): %s",
                  status, str(body)[:120])
        return None
    result = body.get("result") or {}
    pinned = result.get("pinned_message") or {}
    doc = pinned.get("document") or {}
    if doc.get("file_name") != TG_NAME or not doc.get("file_id"):
        return 0
    try:
        _tg_pinned_id = int(pinned.get("message_id"))
    except (TypeError, ValueError):
        _tg_pinned_id = None
    status, fbody = _tg_api("getFile", {"file_id": doc["file_id"]})
    file_path = ((fbody or {}).get("result") or {}).get("file_path")
    if status != 200 or not file_path:
        log.warning("Telegram zaxira fayli yo'li olinmadi (HTTP %s)", status)
        return None
    url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}"
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
        combined = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        log.warning("Telegram zaxiradan o'qilmadi: %s", exc)
        return None
    if not isinstance(combined, dict):
        return None

    ok = 0
    for name in FILES:
        obj = combined.get(name.removesuffix(".json"))
        if obj is None:
            continue
        path = DATA_DIR / name
        tmp = path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2),
                           encoding="utf-8")
            tmp.replace(path)
        except OSError as exc:
            log.warning("Telegram zaxirasidan %s yozilmadi: %s", name, exc)
            continue
        _mark_saved(name)
        ok += 1
    if ok:
        log.info("Telegram zaxiradan tiklandi: %s ta fayl", ok)
    return ok


# --------------------------------------------------------------------------
# Fonda sinxronlash
# --------------------------------------------------------------------------
def _watch() -> None:
    while True:
        try:
            changed = []
            for name in FILES:
                mtime = _mtime(DATA_DIR / name)
                if mtime and mtime > _last_saved.get(name, 0) + 1e-6:
                    changed.append(name)
            if changed:
                if tg_enabled() and tg_push():
                    for name in changed:
                        _mark_saved(name)
                if enabled():
                    for name in changed:
                        if push(name):
                            _mark_saved(name)
        except Exception as exc:  # noqa: BLE001
            log.debug("sync xatosi: %s", exc)
        time.sleep(INTERVAL)


def bootstrap() -> None:
    """Startda: tiklash + fonda sinxronlash."""
    if not (enabled() or tg_enabled()):
        return

    tg_ok: int | None = None
    if tg_enabled():
        tg_ok = tg_pull()

    if enabled():
        if not tg_ok:
            pull()
        if not _gh_blocked():
            _ensure_branch()
            # GitHub'da hali yo'q fayllarni mahalliy nusxadan yuklaymiz
            for name in FILES:
                if name in _found:
                    continue
                if (DATA_DIR / name).exists() and push(name):
                    log.info("GitHub'ga yuklandi: %s", name)
            log.info("GitHub saqlash yoqildi: %s (%s)", REPO, BRANCH)
        else:
            log.info("GitHub saqlash vaqtincha to'xtatilgan: %s (%s)", REPO, BRANCH)

    if tg_enabled():
        if tg_ok == 0:
            tg_push()  # birinchi marta zaxira yaratamiz
        log.info("Telegram pinli zaxira yoqildi (chat %s)", TG_CHAT)

    if enabled() or tg_enabled():
        threading.Thread(target=_watch, name="cloud-sync", daemon=True).start()
