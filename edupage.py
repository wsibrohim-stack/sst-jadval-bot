#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EduPage (time.edupage.org) dars jadvalini avtomatik olish.

Sayt ochiq JSON RPC API orqali jadvalni beradi:
  • getTTViewerData  -> mavjud jadval raqamlari va standart raqam
  • regularttGetData -> sinflar, darslar, kartalar, xonalar, o'qituvchilar

Bu modul AI/token ishlatmaydi: ma'lumotni to'g'ridan-to'g'ri o'qib,
botning schedule.json formatiga aylantiradi.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from paths import read_env

BASE_URL = "https://time.edupage.org"
DEFAULT_CLASS = "SST-101-26"
DAYS_UZ = ["dushanba", "seshanba", "chorshanba", "payshanba",
           "juma", "shanba", "yakshanba"]
DAYS_TITLE = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba",
              "Juma", "Shanba", "Yakshanba"]
TZ = ZoneInfo(read_env("BOT_TZ", "Asia/Tashkent"))


class EduPageError(RuntimeError):
    """EduPage'dan ma'lumot olish/ajratishda xatolik."""


async def _rpc(client: httpx.AsyncClient, base_url: str, path: str,
               func: str, args: list) -> dict:
    url = f"{base_url.rstrip('/')}/{path}?__func={func}"
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Origin": base_url.rstrip("/"),
        "Referer": base_url.rstrip("/") + "/timetable/",
    }
    payload = {"__args": args, "__gsh": "00000000"}
    try:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:  # noqa: BLE001
        raise EduPageError(f"{func}: {exc}") from exc

    if not isinstance(data, dict):
        raise EduPageError(f"{func}: noto'g'ri javob")
    if data.get("e"):
        raise EduPageError(f"{func}: {data.get('em') or data.get('e')}")
    result = data.get("r")
    if not isinstance(result, dict):
        raise EduPageError(f"{func}: bo'sh javob")
    return result


async def fetch_viewer(client: httpx.AsyncClient, base_url: str,
                       year: int) -> dict:
    return await _rpc(client, base_url, "timetable/server/ttviewer.js",
                      "getTTViewerData", [None, year])


async def fetch_regular(client: httpx.AsyncClient, base_url: str,
                        tt_num: str) -> dict:
    return await _rpc(client, base_url, "timetable/server/regulartt.js",
                      "regularttGetData", [None, str(tt_num)])


def school_year(today: date) -> int:
    """EduPage o'quv yili 1-avgustdan boshlanadi."""
    return today.year if today.month >= 8 else today.year - 1


def select_timetable(viewer: dict, today: date) -> dict:
    """Hozirgi haftaga mos jadvalni tanlaydi (standart raqam birinchi)."""
    regular = viewer.get("regular") or {}
    items = [t for t in (regular.get("timetables") or [])
             if isinstance(t, dict) and not t.get("hidden")]
    if not items:
        raise EduPageError("Ochiq jadval topilmadi")

    default_num = str(regular.get("default_num") or "")
    if default_num:
        for t in items:
            if str(t.get("tt_num")) == default_num:
                return t

    for t in items:
        try:
            start = date.fromisoformat(str(t.get("datefrom")))
        except ValueError:
            continue
        if start <= today <= start + timedelta(days=6):
            return t

    for t in items:
        if t.get("year") == school_year(today):
            return t
    return items[0]


def _valid_range(tt: dict, fallback_start: date) -> tuple[date, date]:
    try:
        start = date.fromisoformat(str(tt.get("datefrom")))
    except ValueError:
        start = fallback_start
    text = str(tt.get("text") or "")
    m = re.search(r"(\d{1,2})\.\s*(\d{1,2})\.\s*-\s*"
                  r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})", text)
    if m:
        try:
            end = date(int(m.group(5)), int(m.group(4)), int(m.group(3)))
            if start <= end <= start + timedelta(days=31):
                return start, end
        except ValueError:
            pass
    return start, start + timedelta(days=6)


def _find_class(classes: list[dict], wanted: str) -> dict:
    key = (wanted or "").strip().casefold()
    for c in classes:
        if (c.get("name") or "").strip().casefold() == key:
            return c
    for c in classes:
        if (c.get("short") or "").strip().casefold() == key:
            return c
    for c in classes:
        name = (c.get("name") or "").strip().casefold()
        if name.startswith(key + "-"):
            return c
    raise EduPageError(f"Sinif topilmadi: {wanted}")


def parse_schedule(viewer: dict, regular: dict, class_name: str | None = None,
                   existing_meta: dict | None = None,
                   today: date | None = None) -> dict:
    """EduPage javoblaridan bot formatidagi jadvalni yasaydi."""
    today = today or datetime.now(TZ).date()
    tt = select_timetable(viewer, today)
    tables = {t.get("id"): t.get("data_rows") or []
              for t in (regular.get("dbiAccessorRes") or {}).get("tables") or []}
    if not tables:
        raise EduPageError("Jadval ma'lumotlari bo'sh")

    wanted = class_name or read_env("EDUPAGE_CLASS", DEFAULT_CLASS) or DEFAULT_CLASS
    cls = _find_class(tables.get("classes") or [], wanted)

    periods = {p.get("id"): p for p in tables.get("periods") or []}
    subjects = {s.get("id"): s for s in tables.get("subjects") or []}
    teachers = {t.get("id"): t for t in tables.get("teachers") or []}
    classrooms = {r.get("id"): r for r in tables.get("classrooms") or []}

    cards_by_lesson: dict[str, list[dict]] = defaultdict(list)
    for card in tables.get("cards") or []:
        cards_by_lesson[card.get("lessonid")].append(card)

    days: dict[str, list[dict]] = {d: [] for d in DAYS_UZ}
    seen: set[tuple] = set()
    for lesson in tables.get("lessons") or []:
        if cls.get("id") not in (lesson.get("classids") or []):
            continue
        subj = subjects.get(lesson.get("subjectid")) or {}
        subject = subj.get("short") or subj.get("name") or ""
        if not subject:
            continue
        teacher = ", ".join(
            str(teachers.get(tid, {}).get("short") or "").strip()
            for tid in (lesson.get("teacherids") or [])
            if (teachers.get(tid) or {}).get("short")
        )
        duration = int(lesson.get("durationperiods") or 1)
        for card in cards_by_lesson.get(str(lesson.get("id")), []):
            period = periods.get(str(card.get("period")))
            if not period:
                continue
            start = str(period.get("starttime") or "")
            end = str(period.get("endtime") or "")
            if not start or not end:
                continue
            if duration > 1:
                try:
                    last = periods.get(str(int(card.get("period")) + duration - 1))
                    if last and last.get("endtime"):
                        end = str(last["endtime"])
                except (TypeError, ValueError):
                    pass
            room = ", ".join(
                str((classrooms.get(rid) or {}).get("short")
                    or (classrooms.get(rid) or {}).get("name") or "").strip()
                for rid in (card.get("classroomids") or [])
                if (classrooms.get(rid) or {}).get("short")
                or (classrooms.get(rid) or {}).get("name")
            )
            bits = str(card.get("days") or "")
            for idx, bit in enumerate(bits[:7]):
                if bit != "1":
                    continue
                item = {
                    "start": start,
                    "end": end,
                    "subject": subject,
                    "room": room,
                    "teacher": teacher,
                }
                key = (idx, start, end, subject, room, teacher)
                if key in seen:
                    continue
                seen.add(key)
                days[DAYS_UZ[idx]].append(item)

    for items in days.values():
        items.sort(key=lambda x: (x.get("start", ""), x.get("subject", "")))

    valid_from, valid_to = _valid_range(tt, today)
    meta = dict(existing_meta or {})
    meta["source"] = "time.edupage.org"
    meta["valid_from"] = valid_from.isoformat()
    meta["valid_to"] = valid_to.isoformat()
    meta["tt_num"] = str(tt.get("tt_num") or "")
    meta["updated_at"] = datetime.now(TZ).isoformat(timespec="seconds")
    return {"meta": meta, "days": days}


async def fetch_schedule(class_name: str | None = None,
                         existing_meta: dict | None = None,
                         base_url: str | None = None,
                         today: date | None = None,
                         timeout: float = 35.0) -> dict:
    """EduPage'dan joriy hafta jadvalini olib, bot formatida qaytaradi."""
    base = (base_url or read_env("EDUPAGE_URL", BASE_URL) or BASE_URL).rstrip("/")
    today = today or datetime.now(TZ).date()
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        viewer = await fetch_viewer(client, base, school_year(today))
        tt = select_timetable(viewer, today)
        regular = await fetch_regular(client, base, str(tt.get("tt_num") or ""))
    return parse_schedule(viewer, regular, class_name=class_name,
                          existing_meta=existing_meta, today=today)


def _units(days: dict) -> dict[str, list[tuple]]:
    out: dict[str, list[tuple]] = {}
    for day in DAYS_UZ:
        out[day] = sorted(
            (str(it.get("start") or ""), str(it.get("end") or ""),
             str(it.get("subject") or ""), str(it.get("room") or ""),
             str(it.get("teacher") or ""))
            for it in (days.get(day) or []) if isinstance(it, dict)
        )
    return out


def schedule_changed(old_days: dict, new_days: dict) -> bool:
    return _units(old_days or {}) != _units(new_days or {})


def diff_schedule(old_days: dict, new_days: dict) -> tuple[list[dict], list[dict]]:
    """Qo'shilgan va olib tashlangan darslar ro'yxatini qaytaradi."""
    old_map = _units(old_days or {})
    new_map = _units(new_days or {})
    added: list[dict] = []
    removed: list[dict] = []
    for day in DAYS_UZ:
        old_c = Counter(old_map.get(day, []))
        new_c = Counter(new_map.get(day, []))
        for tup, count in (new_c - old_c).items():
            for _ in range(count):
                added.append(_diff_item(day, tup))
        for tup, count in (old_c - new_c).items():
            for _ in range(count):
                removed.append(_diff_item(day, tup))
    added.sort(key=lambda x: (DAYS_UZ.index(x["day"]), x["start"], x["subject"]))
    removed.sort(key=lambda x: (DAYS_UZ.index(x["day"]), x["start"], x["subject"]))
    return added, removed


def _diff_item(day: str, tup: tuple) -> dict:
    return {
        "day": day,
        "start": tup[0],
        "end": tup[1],
        "subject": tup[2],
        "room": tup[3],
        "teacher": tup[4],
    }
