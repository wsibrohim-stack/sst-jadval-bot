#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
O'zbekiston bayramlari.

Har bir bayram uchun: nomi, emoji, boshlangan yili (bo'lsa) va izoh.
`describe()` matnli ko'rinish, `week_list()` hafta bayramlarini qaytaradi.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Holiday:
    month: int
    day: int
    name: str
    emoji: str
    since: int | None = None      # boshlangan yil (bo'lsa)
    note: str = ""                # qo'shimcha izoh
    year: int | None = None       # faqat shu yilga tegishli (hijriy bayramlar)

    def date_in(self, year: int) -> date:
        return date(year, self.month, self.day)


# --- doimiy sanali bayramlar ------------------------------------------------
FIXED: list[Holiday] = [
    Holiday(1, 1, "Yangi yil", "🎄"),
    Holiday(1, 14, "Vatan himoyachilari kuni", "🛡", 1993),
    Holiday(3, 8, "Xotin-qizlar kuni", "🌷"),
    Holiday(3, 21, "Navro'z bayrami", "🌸"),
    Holiday(5, 9, "Xotira va qadrlash kuni", "🕯", 1999),
    Holiday(9, 1, "Mustaqillik kuni", "🇺🇿", 1991),
    Holiday(10, 1, "O'qituvchi va murabbiylar kuni", "📚", 1997),
    Holiday(12, 8, "Konstitutsiya kuni", "📜", 1992),
]

# --- hijriy (oy taqvimi) bayramlari: sana har yil suriladi -------------------
LUNAR: list[Holiday] = [
    Holiday(3, 20, "Ramazon hayiti", "🌙", year=2026),
    Holiday(3, 9, "Ramazon hayiti", "🌙", year=2027),
    Holiday(2, 26, "Ramazon hayiti", "🌙", year=2028),
    Holiday(5, 27, "Qurbon hayiti", "🐐", year=2026),
    Holiday(5, 17, "Qurbon hayiti", "🐐", year=2027),
    Holiday(5, 5, "Qurbon hayiti", "🐐", year=2028),
]

MONTHS_UZ = ["yanvar", "fevral", "mart", "aprel", "may", "iyun",
             "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]


def find(d: date) -> Holiday | None:
    """Shu sanadagi bayram (bo'lmasa None)."""
    for h in LUNAR:
        if h.year == d.year and h.month == d.month and h.day == d.day:
            return h
    for h in FIXED:
        if h.month == d.month and h.day == d.day:
            return h
    return None


def _since_text(h: Holiday, d: date) -> str:
    if h.since:
        years = d.year - h.since
        days = (d - date(h.since, h.month, h.day)).days
        return f"{h.since}-yildan beri — <b>{years} yil</b> ({days:,} kun)".replace(",", " ")
    if h.year:
        return "Hijriy taqvim bo'yicha (har yili 11 kun oldin suriladi)"
    return "Har yili nishonlanadi"


def describe(d: date, today: date | None = None) -> str:
    """Telegram (HTML) uchun bayram bloki. Bayram bo'lmasa — ''."""
    h = find(d)
    if h is None:
        return ""
    today = today or date.today()
    label = "BUGUN BAYRAM" if d == today else "BAYRAM"
    return (f"🎉 <b>{label}</b>\n"
            f"{h.emoji} <b>{h.name}</b>\n"
            f"<i>{_since_text(h, d)}</i>")


def short(d: date) -> str:
    """Rasm uchun qisqa yozuv: '8-dek — Konstitutsiya kuni (34 yil)'."""
    h = find(d)
    if h is None:
        return ""
    tail = f" ({d.year - h.since} yil)" if h.since else ""
    return f"{d.day}-{MONTHS_UZ[d.month - 1][:3]} — {h.name}{tail}"


def plain(d: date) -> str:
    """AI va oddiy matn uchun: 'Konstitutsiya kuni — 1992-yildan beri, 34 yil (12 418 kun)'."""
    h = find(d)
    if h is None:
        return ""
    if h.since:
        years = d.year - h.since
        days = (d - date(h.since, h.month, h.day)).days
        days_txt = f"{days:,}".replace(",", " ")
        return (f"{h.name} — {h.since}-yildan beri, {years} yil "
                f"({days_txt} kun)")
    if h.year:
        return f"{h.name} — hijriy taqvim bo'yicha"
    return h.name


def week_list(start: date, days: int = 7) -> list[tuple[date, Holiday]]:
    out = []
    for i in range(days):
        d = start + timedelta(days=i)
        h = find(d)
        if h:
            out.append((d, h))
    return out


if __name__ == "__main__":
    for i in range(366):
        d = date(2026, 1, 1) + timedelta(days=i)
        if find(d):
            print(d.isoformat(), "|", short(d))
