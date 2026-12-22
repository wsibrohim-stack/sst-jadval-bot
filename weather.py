#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ob-havo ma'lumotlari (wttr.in + Open-Meteo zaxira).

Asosiy manba — https://wttr.in (j1 formati, kalit talab qilmaydi).
U ishlamasa — Open-Meteo (geokoding + prognoz) sinab ko'riladi.
Barcha matnlar Telegram HTML formatida qaytariladi.
"""
from __future__ import annotations

import html
import logging
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx

log = logging.getLogger("dars-bot")

TZ = ZoneInfo("Asia/Tashkent")

CITY_ALIASES = {
    "toshkent": "Tashkent",
    "tashkent": "Tashkent",
    "samarqand": "Samarkand",
    "samarkand": "Samarkand",
    "buxoro": "Bukhara",
    "buxara": "Bukhara",
    "xorazm": "Khiva",
    "urganch": "Urgench",
    "fargona": "Fergana",
    "farg'ona": "Fergana",
    "andijon": "Andijan",
    "namangan": "Namangan",
    "nukus": "Nukus",
    "qarshi": "Qarshi",
    "termiz": "Termez",
    "jizzax": "Jizzakh",
    "guliston": "Guliston",
    "navoiy": "Navoi",
    "navoi": "Navoi",
    "moscow": "Moscow",
    "moskva": "Moscow",
    "dubai": "Dubai",
    "istanbul": "Istanbul",
}


def _e(text) -> str:
    return html.escape(str(text), quote=False)


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def weather_desc_uz(code: int, fallback: str = "") -> str:
    """wttr.in (WWO) kodini o'zbekcha tavsifga aylantiradi."""
    if code == 113:
        return "☀️ Quyoshli"
    if code == 116:
        return "⛅ Qisman bulutli"
    if code in (119, 122):
        return "☁️ Bulutli"
    if code in (143, 248, 260):
        return "🌫 Tumanli"
    if code in (200, 386, 389, 392, 395):
        return "⛈ Momaqaldiroq"
    if code in (227, 230, 323, 326, 329, 332, 335, 338, 368, 371):
        return "❄️ Qorli"
    if code in (179, 182, 185, 281, 284, 311, 314, 317, 320, 350,
                362, 365, 374, 377):
        return "🌧 Muzli yomg'ir"
    if code in (176, 263, 266, 293, 296, 299, 302, 305, 308, 353, 356, 359):
        return "🌧 Yomg'irli"
    return fallback or "🌤 Ochiq"


def wmo_desc_uz(code: int) -> str:
    """Open-Meteo (WMO) kodini o'zbekcha tavsifga aylantiradi."""
    if code == 0:
        return "☀️ Quyoshli"
    if code in (1, 2):
        return "⛅ Qisman bulutli"
    if code == 3:
        return "☁️ Bulutli"
    if code in (45, 48):
        return "🌫 Tumanli"
    if code in (51, 53, 55, 56, 57):
        return "🌦 Mayda yomg'ir"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "🌧 Yomg'irli"
    if code in (71, 73, 75, 77, 85, 86):
        return "❄️ Qorli"
    if code in (95, 96, 99):
        return "⛈ Momaqaldiroq"
    return "🌤 Ochiq"


def resolve_city(city: str) -> str:
    raw = (city or "Toshkent").strip()
    return CITY_ALIASES.get(raw.lower(), raw)


def _max_of(items: list[dict], key: str) -> int:
    best = 0
    for item in items or []:
        try:
            best = max(best, _int(item.get(key, 0)))
        except Exception:  # noqa: BLE001
            continue
    return best


def _wttr_day_summary(day: dict) -> dict | None:
    """wttr.in `weather[i]` dan kunlik qisqa ma'lumot."""
    if not isinstance(day, dict):
        return None
    hourly = day.get("hourly") if isinstance(day.get("hourly"), list) else []
    midday = next(
        (h for h in hourly if _int(h.get("time"), 0) == 1200),
        hourly[len(hourly) // 2] if hourly else None,
    )
    condition = ""
    if isinstance(midday, dict):
        desc = midday.get("weatherDesc") or []
        fallback = desc[0].get("value", "") if desc and isinstance(desc[0], dict) else ""
        condition = weather_desc_uz(_int(midday.get("weatherCode"), 0), fallback)
    return {
        "min": _int(day.get("mintempC"), 0),
        "max": _int(day.get("maxtempC"), 0),
        "rain": _max_of(hourly, "chanceofrain"),
        "snow": _max_of(hourly, "chanceofsnow"),
        "thunder": _max_of(hourly, "chanceofthunder"),
        "condition": condition,
    }


def summarize_wttr(data: dict) -> dict | None:
    """wttr.in javobidan bugungi kun uchun batafsil ma'lumot ajratadi."""
    try:
        cur = (data.get("current_condition") or [])[0]
    except (IndexError, AttributeError, TypeError):
        return None
    if not isinstance(cur, dict):
        return None

    weather_days = data.get("weather") if isinstance(data.get("weather"), list) else []
    day = weather_days[0] if weather_days and isinstance(weather_days[0], dict) else {}
    hourly = day.get("hourly") if isinstance(day.get("hourly"), list) else []
    morning = [h for h in hourly if 300 <= _int(h.get("time"), 0) <= 900]
    midday = next(
        (h for h in hourly if _int(h.get("time"), 0) == 1200),
        hourly[0] if hourly else None,
    )

    desc = cur.get("weatherDesc") or []
    fallback = desc[0].get("value", "") if desc and isinstance(desc[0], dict) else ""
    midday_condition = None
    if isinstance(midday, dict):
        mdesc = midday.get("weatherDesc") or []
        mfallback = mdesc[0].get("value", "") if mdesc and isinstance(mdesc[0], dict) else ""
        midday_condition = weather_desc_uz(_int(midday.get("weatherCode"), 0), mfallback)

    tomorrow = _wttr_day_summary(weather_days[1]) if len(weather_days) > 1 else None

    return {
        "temp": _int(cur.get("temp_C"), 0),
        "feels": _int(cur.get("FeelsLikeC"), 0),
        "humidity": _int(cur.get("humidity"), 0),
        "wind": _int(cur.get("windspeedKmph"), 0),
        "condition": weather_desc_uz(_int(cur.get("weatherCode"), 0), fallback),
        "min": _int(day.get("mintempC"), 0) if day else None,
        "max": _int(day.get("maxtempC"), 0) if day else None,
        "rain": _max_of(hourly, "chanceofrain"),
        "snow": _max_of(hourly, "chanceofsnow"),
        "thunder": _max_of(hourly, "chanceofthunder"),
        "morningRain": _max_of(morning, "chanceofrain"),
        "morningSnow": _max_of(morning, "chanceofsnow"),
        "middayCondition": midday_condition,
        "tomorrow": tomorrow,
        "approximate": False,
        "source": "wttr.in",
    }


# --------------------------------------------------------------------------
# Open-Meteo zaxira manbasi
# --------------------------------------------------------------------------
def _om_hourly(hourly: dict) -> list[dict]:
    times = hourly.get("time") if isinstance(hourly, dict) else None
    if not isinstance(times, list):
        return []
    rains = hourly.get("precipitation_probability") or []
    codes = hourly.get("weather_code") or []
    out = []
    for i, stamp in enumerate(times):
        rain = _int(rains[i], 0) if i < len(rains) else 0
        code = _int(codes[i], 0) if i < len(codes) else 0
        out.append({"time": str(stamp), "rain": rain, "code": code})
    return out


def _om_day_summary(hourly_all: list[dict], day_iso: str,
                    code: int | None = None) -> dict | None:
    hours = [h for h in hourly_all if h["time"].startswith(day_iso)]
    if not hours:
        return None
    rain = max((h["rain"] for h in hours), default=0)
    snow = max((h["rain"] for h in hours if h["code"] in (71, 73, 75, 77, 85, 86)),
               default=0)
    thunder = max((h["rain"] for h in hours if h["code"] in (95, 96, 99)),
                  default=0)
    midday = next((h for h in hours if h["time"][11:13] == "12"), hours[len(hours) // 2])
    return {
        "rain": rain,
        "snow": snow,
        "thunder": thunder,
        "condition": wmo_desc_uz(code if code is not None else midday["code"]),
    }


def summarize_open_meteo(data: dict, tz_name: str = "Asia/Tashkent") -> dict | None:
    try:
        cur = data.get("current") or {}
        daily = data.get("daily") or {}
        daily_time = daily.get("time") or []
        if not cur or not daily_time:
            return None
        temp = _int(cur.get("temperature_2m"), 0)
        feels = _int(cur.get("apparent_temperature"), 0)
        humidity = _int(cur.get("relative_humidity_2m"), 0)
        wind = _int(cur.get("wind_speed_10m"), 0)
        code = _int(cur.get("weather_code"), 0)
        condition = wmo_desc_uz(code)

        hourly_all = _om_hourly(data.get("hourly") or {})
        today_iso = str(daily_time[0])
        today_hours = [h for h in hourly_all if h["time"].startswith(today_iso)]
        morning = [
            h for h in today_hours
            if 3 <= _int(h["time"][11:13], 0) <= 9
        ]
        midday = next(
            (h for h in today_hours if h["time"][11:13] == "12"),
            today_hours[len(today_hours) // 2] if today_hours else None,
        )
        today = _om_day_summary(hourly_all, today_iso, code)

        max_list = daily.get("temperature_2m_max") or []
        min_list = daily.get("temperature_2m_min") or []
        wcode_list = daily.get("weather_code") or []
        tomorrow = None
        if len(daily_time) > 1:
            t_iso = str(daily_time[1])
            t_code = _int(wcode_list[1], 0) if len(wcode_list) > 1 else None
            t_om = _om_day_summary(hourly_all, t_iso, t_code) or {}
            tomorrow = {
                "min": _int(min_list[1], 0) if len(min_list) > 1 else 0,
                "max": _int(max_list[1], 0) if len(max_list) > 1 else 0,
                "rain": _int(t_om.get("rain"), 0),
                "snow": _int(t_om.get("snow"), 0),
                "thunder": _int(t_om.get("thunder"), 0),
                "condition": t_om.get("condition") or wmo_desc_uz(t_code or 0),
            }

        return {
            "temp": temp,
            "feels": feels,
            "humidity": humidity,
            "wind": wind,
            "condition": condition,
            "min": _int(min_list[0], 0) if min_list else None,
            "max": _int(max_list[0], 0) if max_list else None,
            "rain": _int((today or {}).get("rain"), 0),
            "snow": _int((today or {}).get("snow"), 0),
            "thunder": _int((today or {}).get("thunder"), 0),
            "morningRain": max((h["rain"] for h in morning), default=0),
            "morningSnow": max(
                (h["rain"] for h in morning if h["code"] in (71, 73, 75, 77, 85, 86)),
                default=0,
            ),
            "middayCondition": wmo_desc_uz(midday["code"]) if midday else condition,
            "tomorrow": tomorrow,
            "approximate": False,
            "source": "open-meteo.com",
        }
    except Exception as exc:  # noqa: BLE001
        log.debug("Open-Meteo javobi tahlil qilinmadi: %s", exc)
        return None


async def _fetch_wttr(client: httpx.AsyncClient, query: str) -> dict | None:
    url = f"https://wttr.in/{query}"
    resp = await client.get(url, params={"format": "j1"})
    if resp.status_code != 200:
        return None
    try:
        data = resp.json()
    except Exception:  # noqa: BLE001
        return None
    return summarize_wttr(data)


async def _fetch_open_meteo(client: httpx.AsyncClient, query: str) -> dict | None:
    geo = await client.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": query, "count": 1, "language": "en", "format": "json"},
    )
    if geo.status_code != 200:
        return None
    results = (geo.json() or {}).get("results") or []
    if not results:
        return None
    place = results[0]
    lat, lon = place.get("latitude"), place.get("longitude")
    if lat is None or lon is None:
        return None
    resp = await client.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current": ("temperature_2m,relative_humidity_2m,"
                        "apparent_temperature,weather_code,wind_speed_10m"),
            "daily": ("weather_code,temperature_2m_max,temperature_2m_min,"
                      "precipitation_probability_max"),
            "hourly": "precipitation_probability,weather_code",
            "timezone": "Asia/Tashkent",
            "forecast_days": 2,
        },
    )
    if resp.status_code != 200:
        return None
    return summarize_open_meteo(resp.json())


async def fetch_weather(city: str = "Toshkent") -> dict | None:
    """Ob-havo ma'lumotini oladi; imkoni bo'lmasa None qaytaradi."""
    query = resolve_city(city)
    headers = {"User-Agent": "curl/8.0"}
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True,
                                     headers=headers) as client:
            try:
                summary = await _fetch_wttr(client, query)
            except Exception as exc:  # noqa: BLE001
                log.debug("wttr.in xatosi: %s", exc)
                summary = None
            if summary:
                summary["query"] = query
                return summary

            try:
                summary = await _fetch_open_meteo(client, query)
            except Exception as exc:  # noqa: BLE001
                log.debug("Open-Meteo xatosi: %s", exc)
                summary = None
            if summary:
                summary["query"] = query
                return summary
    except Exception as exc:  # noqa: BLE001
        log.debug("Ob-havo xizmatiga ulanmadi: %s", exc)
    return None


# --------------------------------------------------------------------------
# Formatlash
# --------------------------------------------------------------------------
def _temp(value: int | None) -> str:
    return "—" if value is None else f"{value}°C"


def format_weather_details(weather: dict | None, city: str = "Toshkent") -> str:
    lines = [f"🌤 <b>{_e(city)} shahri ob-havosi</b>"]
    if not weather:
        lines += ["", "⚠️ Ob-havo ma'lumotini olib bo'lmadi.",
                  "<i>Birozdan keyin qayta urinib ko'ring.</i>"]
        return "\n".join(lines)

    lines.append(
        f"🌡 Hozir: <b>{_temp(weather.get('temp'))}</b> "
        f"(his qilinadi: {_temp(weather.get('feels'))})")
    if weather.get("max") is not None and weather.get("min") is not None:
        lines.append(f"📅 Bugun: kunduzi {weather['max']}°C, "
                     f"kechasi {weather['min']}°C")
    condition = str(weather.get("condition") or "🌤 Ochiq")
    midday = weather.get("middayCondition")
    if midday and midday != condition:
        condition += f" (kunduzi: {midday})"
    lines.append(f"☁️ Holat: {_e(condition)}")
    lines.append(f"🌧 Yomg'ir ehtimoli: <b>{weather.get('rain', 0)}%</b> "
                 f"(ertalab: {weather.get('morningRain', 0)}%)")
    if weather.get("snow", 0) > 0 or weather.get("morningSnow", 0) > 0:
        lines.append(f"❄️ Qor ehtimoli: <b>{weather.get('snow', 0)}%</b> "
                     f"(ertalab: {weather.get('morningSnow', 0)}%)")
    if weather.get("thunder", 0) > 0:
        lines.append(f"⛈ Momaqaldiroq ehtimoli: {weather['thunder']}%")
    lines.append(f"💧 Namlik: {weather.get('humidity', 0)}%")
    lines.append(f"💨 Shamol: {weather.get('wind', 0)} km/soat")
    if weather.get("approximate"):
        lines.append("⚠️ Ma'lumot taxminiy")
    return "\n".join(lines)


def format_weather_short(weather: dict | None, city: str | None = None) -> str:
    """Ertalabki xabar va hisobot uchun qisqa ob-havo bloki."""
    lines = []
    if city:
        lines.append(f"🌤 <b>{_e(city)} ob-havosi</b>")
    if not weather:
        lines.append("⚠️ Ob-havo ma'lumotini olib bo'lmadi.")
        return "\n".join(lines)

    lines.append(
        f"🌡 Hozir: <b>{_temp(weather.get('temp'))}</b> "
        f"(his: {_temp(weather.get('feels'))}) · {_e(weather.get('condition'))}")
    if weather.get("max") is not None and weather.get("min") is not None:
        lines.append(f"📅 Kunduzi {weather['max']}°C, kechasi {weather['min']}°C")
    rain_line = (f"🌧 Yomg'ir: <b>{weather.get('rain', 0)}%</b> "
                 f"(ertalab: {weather.get('morningRain', 0)}%)")
    if weather.get("snow", 0) > 0 or weather.get("morningSnow", 0) > 0:
        rain_line += (f" · ❄️ Qor: <b>{weather.get('snow', 0)}%</b> "
                      f"(ertalab: {weather.get('morningSnow', 0)}%)")
    if weather.get("thunder", 0) > 0:
        rain_line += f" · ⛈ {weather['thunder']}%"
    rain_line += f" · 💧 {weather.get('humidity', 0)}%"
    lines.append(rain_line)
    lines.append(f"💨 Shamol: {weather.get('wind', 0)} km/soat")
    return "\n".join(lines)


def format_tomorrow_short(tomorrow: dict | None) -> str:
    if not tomorrow:
        return ""
    parts = [f"📅 {tomorrow.get('min', 0)}…{tomorrow.get('max', 0)}°C"]
    if tomorrow.get("condition"):
        parts.append(_e(tomorrow["condition"]))
    rain = int(tomorrow.get("rain") or 0)
    if rain:
        parts.append(f"🌧 {rain}%")
    if int(tomorrow.get("snow") or 0) > 0:
        parts.append(f"❄️ {int(tomorrow['snow'])}%")
    if int(tomorrow.get("thunder") or 0) > 0:
        parts.append(f"⛈ {int(tomorrow['thunder'])}%")
    return " · ".join(parts)
