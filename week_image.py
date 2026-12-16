#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Haftalik dars jadvalini chiroyli PNG rasmga aylantiruvchi modul.

Dizayn: gradient sarlavha + har kun uchun karta, vaqt ustuni qat'iy tekislangan,
xona belgilari o'ng tomonda. Bugungi kun ramka bilan ajratiladi.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from paths import SCHEDULE_FILE, WEEK_IMAGE as CACHE_FILE, read_env
from holidays import week_list, short as holiday_short

FONT_DIR = Path(r"C:\Windows\Fonts")
LINUX_FONTS = Path("/usr/share/fonts/truetype/dejavu")

DAYS = ["dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba"]
DAYS_TITLE = ["DUSHANBA", "SESHANBA", "CHORSHANBA", "PAYSHANBA", "JUMA", "SHANBA", "YAKSHANBA"]
DAYS_SHORT = ["DU", "SE", "CH", "PA", "JU", "SH", "YA"]
MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun",
          "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]

DAY_COLORS = [
    (67, 56, 202),    # dushanba — indigo
    (8, 145, 178),    # seshanba — cyan
    (124, 58, 237),   # chorshanba — violet
    (219, 39, 119),   # payshanba — pink
    (234, 88, 12),    # juma — orange
    (100, 116, 139),  # shanba — slate
    (100, 116, 139),  # yakshanba — slate
]

BG_TOP = (248, 250, 252)
BG_BOTTOM = (232, 238, 247)
INK = (15, 23, 42)
MUTED = (100, 116, 139)
FAINT = (148, 163, 184)
LINE = (235, 240, 247)
CARD = (255, 255, 255)

W = 1080
M = 44
CARD_R = 28
HEADER_H = 80
ROW_H = 78


# --------------------------------------------------------------------------
# Shriftlar
# --------------------------------------------------------------------------
def _font(size: int, weight: str = "regular") -> ImageFont.FreeTypeFont:
    options = {
        "bold": ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf",
                 "DejaVuSans-Bold.ttf"],
        "semibold": ["seguisb.ttf", "segoeuib.ttf", "arialbd.ttf",
                     "DejaVuSans-Bold.ttf"],
        "regular": ["segoeui.ttf", "arial.ttf", "calibri.ttf",
                    "DejaVuSans.ttf"],
    }[weight]
    for name in options:
        for folder in (FONT_DIR, LINUX_FONTS):
            path = folder / name
            if path.exists():
                return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


# --------------------------------------------------------------------------
# Chizish yordamchilari
# --------------------------------------------------------------------------
def _gradient(size, stops, angle: float = 0.0) -> Image.Image:
    """Ko'p nuqtali gradient. stops = [(0.0, (r,g,b)), ..., (1.0, ...)]."""
    strip = Image.new("RGB", (1024, 1))
    px = strip.load()
    for x in range(1024):
        t = x / 1023
        color = stops[-1][1]
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                k = (t - p0) / (p1 - p0) if p1 > p0 else 0
                color = tuple(int(c0[j] + (c1[j] - c0[j]) * k) for j in range(3))
                break
        px[x, 0] = color

    w, h = size
    if not angle:
        return strip.resize((w, h), Image.BICUBIC)

    side = int(max(w, h) * 1.7)
    big = strip.resize((side, side), Image.BICUBIC).rotate(
        angle, resample=Image.BICUBIC, expand=False)
    left = (side - w) // 2
    top = (side - h) // 2
    return big.crop((left, top, left + w, top + h))


def _round_mask(size, radius) -> Image.Image:
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return mask


def _shadow(canvas, box, radius=CARD_R, alpha=28, blur=12, dy=8):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    pad = blur * 3
    layer = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [pad, pad + dy, pad + w, pad + h + dy], radius=radius,
        fill=(15, 23, 42, alpha))
    canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)),
                           (x0 - pad, y0 - pad))


def _card(canvas, box, radius=CARD_R, shadow=True):
    if shadow:
        _shadow(canvas, box)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [0, 0, w - 1, h - 1], radius=radius, fill=CARD + (255,))
    canvas.alpha_composite(layer, (x0, y0))


def _alpha_round(canvas, box, radius, fill):
    """Yarim shaffof to'rtburchakni to'g'ri (alpha-blend bilan) chizadi."""
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [0, 0, w - 1, h - 1], radius=radius, fill=fill)
    canvas.alpha_composite(layer, (x0, y0))


def _pill(draw, x, y_right, text, font, fg, bg, pad_x=12, height=30) -> int:
    """O'ng chetiga tekislangan pill. Chap x koordinatasini qaytaradi."""
    tw = draw.textlength(text, font=font)
    x0 = x - (tw + pad_x * 2)
    draw.rounded_rectangle([x0, y_right, x, y_right + height],
                           radius=height // 2, fill=bg)
    draw.text((x0 + pad_x, y_right + height / 2 - 1), text, font=font,
              fill=fg, anchor="lm")
    return x0


def _short_date(d: date) -> str:
    return f"{d.day}-{MONTHS[d.month - 1]}"


def _fit(draw, text: str, size: int, max_w: int, weight="semibold"):
    """Matn sig'masa — shriftni kichraytiradi, keyin '…' qo'yadi."""
    for step in (0, 2, 4):
        font = _font(size - step, weight)
        if draw.textlength(text, font=font) <= max_w:
            return text, font
    font = _font(size - 4, weight)
    while text and draw.textlength(text + "…", font=font) > max_w:
        text = text[:-1]
    return text + "…", font


# --------------------------------------------------------------------------
# Asosiy render
# --------------------------------------------------------------------------
def render_week_image(schedule: dict | None = None,
                      out_path: Path | None = None) -> Path:
    if schedule is None:
        with SCHEDULE_FILE.open("r", encoding="utf-8") as fh:
            schedule = json.load(fh)
    out_path = out_path or CACHE_FILE

    meta = schedule.get("meta", {})
    days_data = schedule.get("days", {})
    today = datetime.now().date()
    monday = today - timedelta(days=today.weekday())
    hol = week_list(monday, 7)

    f_title = _font(54, "bold")
    f_hero_sub = _font(21, "regular")
    f_chip = _font(17, "semibold")
    f_day = _font(25, "bold")
    f_day_sub = _font(16, "regular")
    f_time = _font(22, "bold")
    f_time_end = _font(15, "regular")
    f_subject = _font(22, "semibold")
    f_teacher = _font(16, "regular")
    f_room = _font(15, "semibold")
    f_rest = _font(19, "regular")
    f_foot = _font(15, "regular")
    f_foot_b = _font(15, "semibold")
    f_hol = _font(18, "semibold")

    # ---- kunlar guruhlari (ketma-ket dam olish kunlari birlashadi) ----
    groups: list[tuple[list[int], list[dict]]] = []
    idx = 0
    while idx < 7:
        items = days_data.get(DAYS[idx], []) or []
        if items:
            groups.append(([idx], items))
            idx += 1
        else:
            run = [idx]
            idx += 1
            while idx < 7 and not (days_data.get(DAYS[idx], []) or []):
                run.append(idx)
                idx += 1
            groups.append((run, []))

    total_lessons = sum(len(v or []) for v in days_data.values())
    subjects = {str(it.get("subject", "")).strip()
                for v in days_data.values() for it in (v or [])
                if str(it.get("subject", "")).strip()}
    busy_days = sum(1 for v in days_data.values() if v)

    # ---- balandlik ----
    gap = 18
    body_h = 0
    for run, items in groups:
        if items:
            body_h += HEADER_H + len(items) * ROW_H + 8
        else:
            body_h += 98
        body_h += gap
    body_h -= gap

    hero_h = 210
    footer_h = 64
    hol_h = (44 + len(hol) * 34 + 18) if hol else 0
    total_h = M + hero_h + 28 + body_h + hol_h + footer_h + M

    canvas = Image.new("RGBA", (W, total_h), BG_BOTTOM + (255,))
    canvas.alpha_composite(
        _gradient((W, total_h), [(0.0, BG_TOP), (1.0, BG_BOTTOM)],
                  angle=12).convert("RGBA"))
    draw = ImageDraw.Draw(canvas)

    # ---------------- Hero ----------------
    hx0, hy0 = M, M
    hx1, hy1 = W - M, M + hero_h
    hw, hh = hx1 - hx0, hy1 - hy0

    _shadow(canvas, (hx0, hy0, hx1, hy1), radius=36, alpha=60, blur=18, dy=10)

    head = _gradient((hw, hh),
                     [(0.0, (49, 46, 129)),
                      (0.55, (79, 70, 229)),
                      (1.0, (147, 51, 234))],
                     angle=18).convert("RGBA")
    head.putalpha(_round_mask((hw, hh), 36))

    blobs = Image.new("RGBA", (hw, hh), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blobs)
    bd.ellipse([hw - 210, -110, hw + 70, 170], fill=(255, 255, 255, 30))
    bd.ellipse([hw - 130, 90, hw + 30, 250], fill=(236, 72, 153, 60))
    bd.ellipse([-90, 110, 120, 320], fill=(255, 255, 255, 16))
    blobs = blobs.filter(ImageFilter.GaussianBlur(34))
    blobs.putalpha(Image.composite(blobs.split()[3],
                                   Image.new("L", (hw, hh), 0),
                                   _round_mask((hw, hh), 36)))
    head.alpha_composite(blobs)
    canvas.alpha_composite(head, (hx0, hy0))

    # kichik chip: guruh
    group_txt = str(meta.get("group") or "SST")
    tw = draw.textlength(group_txt, font=f_chip)
    _alpha_round(canvas, (hx0 + 44, hy0 + 34, hx0 + 44 + tw + 34, hy0 + 68),
                 17, (255, 255, 255, 46))
    draw.text((hx0 + 44 + 17, hy0 + 51), group_txt, font=f_chip,
              fill=(255, 255, 255), anchor="lm")

    draw.text((hx0 + 42, hy0 + 84), "HAFTA JADVALI", font=f_title,
              fill=(255, 255, 255))

    saturday = monday + timedelta(days=5)
    years = (f"{monday.year}" if monday.year == saturday.year
             else f"{monday.year}/{saturday.year}")
    week_txt = f"{_short_date(monday)} – {_short_date(saturday)}  ·  {years}"
    draw.text((hx0 + 46, hy0 + 162), week_txt, font=f_hero_sub,
              fill=(214, 222, 255))

    # statistika pillari (o'ng pastda)
    def stat_pill(right: int, text: str) -> int:
        tw = draw.textlength(text, font=f_chip)
        width = tw + 28
        _alpha_round(canvas, (right - width, hy0 + 148, right, hy0 + 180),
                     16, (255, 255, 255, 46))
        draw.text((right - width / 2, hy0 + 164), text, font=f_chip,
                  fill=(255, 255, 255), anchor="mm")
        return right - width

    stat_right = stat_pill(hx1 - 40, f"{busy_days} kun dars")
    stat_pill(stat_right - 10, f"{len(subjects)} fan")

    # ---------------- Kunlar ----------------
    y = hy1 + 28
    for run, items in groups:
        x0, x1 = M, W - M

        if not items:
            # dam olish kuni(lari)
            card_h = 98
            _card(canvas, (x0, y, x1, y + card_h), radius=24)
            color = DAY_COLORS[run[0]]
            names = " · ".join(DAYS_TITLE[i] for i in run)
            draw.rounded_rectangle([x0 + 24, y + 23, x0 + 76, y + 75],
                                   radius=16, fill=color + (255,))
            badge = "SH" if len(run) > 1 else DAYS_SHORT[run[0]]
            draw.text((x0 + 50, y + 49), badge, font=_font(18, "bold"),
                      fill=(255, 255, 255), anchor="mm")
            draw.text((x0 + 92, y + 28), names, font=_font(22, "bold"),
                      fill=INK)
            draw.text((x0 + 92, y + 58), "Dam olish kuni", font=f_day_sub,
                      fill=MUTED)
            _pill(draw, x1 - 24, y + 34, "dars yo'q", _font(14, "semibold"),
                  MUTED, (241, 245, 249), pad_x=12, height=30)
            y += card_h + gap
            continue

        card_h = HEADER_H + len(items) * ROW_H + 8
        _card(canvas, (x0, y, x1, y + card_h))

        is_today = today.weekday() in run
        color = DAY_COLORS[run[0]]

        if is_today:
            draw.rounded_rectangle([x0, y, x1 - 1, y + card_h - 1],
                                   radius=CARD_R, outline=color + (255,),
                                   width=3)

        # sarlavha
        draw.rounded_rectangle([x0 + 24, y + 15, x0 + 76, y + 67],
                               radius=16, fill=color + (255,))
        draw.text((x0 + 50, y + 41), DAYS_SHORT[run[0]], font=_font(18, "bold"),
                  fill=(255, 255, 255), anchor="mm")

        draw.text((x0 + 92, y + 19), DAYS_TITLE[run[0]], font=f_day, fill=INK)
        date_line = _short_date(monday + timedelta(days=run[0]))
        draw.text((x0 + 92, y + 51), date_line, font=f_day_sub, fill=MUTED)

        if is_today:
            bw = draw.textlength(date_line, font=f_day_sub)
            bw2 = draw.textlength("BUGUN", font=_font(12, "bold")) + 18
            _pill(draw, x0 + 92 + bw + 10 + bw2, y + 50, "BUGUN",
                  _font(12, "bold"), (255, 255, 255), color,
                  pad_x=9, height=22)

        _pill(draw, x1 - 24, y + 24, f"{len(items)} dars",
              _font(14, "semibold"), color,
              tuple(min(255, int(c + (255 - c) * 0.86)) for c in color),
              pad_x=12, height=30)

        draw.line([x0 + 24, y + HEADER_H, x1 - 24, y + HEADER_H],
                  fill=LINE, width=2)

        # darslar
        room_w = 0
        for it in items:
            if it.get("room"):
                room_w = max(room_w, draw.textlength(
                    str(it["room"]), font=f_room) + 26)
        room_w = max(room_w, 62)

        for i, it in enumerate(items):
            ry = y + HEADER_H + i * ROW_H

            start = str(it.get("start", "") or "")
            end = str(it.get("end", "") or "")
            draw.text((x0 + 28, ry + 18), start, font=f_time, fill=color)
            draw.text((x0 + 29, ry + 46), f"– {end}" if end else "",
                      font=f_time_end, fill=FAINT)

            draw.line([x0 + 156, ry + 14, x0 + 156, ry + ROW_H - 14],
                      fill=LINE, width=2)

            subject = str(it.get("subject", "—"))
            max_subject_w = (x1 - 24 - room_w - 18) - (x0 + 180) - 14
            subject, f_subj = _fit(draw, subject, 22, max_subject_w)
            draw.text((x0 + 180, ry + 16), subject, font=f_subj, fill=INK)

            teacher = str(it.get("teacher", "") or "")
            if teacher:
                draw.text((x0 + 181, ry + 45), teacher, font=f_teacher,
                          fill=MUTED)

            room = str(it.get("room", "") or "")
            if room:
                _pill(draw, x1 - 24, ry + 22, room, f_room, INK,
                      (241, 245, 249), pad_x=13, height=34)

            if i < len(items) - 1:
                draw.line([x0 + 28, ry + ROW_H, x1 - 28, ry + ROW_H],
                          fill=(244, 247, 251), width=1)

        y += card_h + gap

    # ---------------- Bayramlar ----------------
    if hol:
        card_h = hol_h
        x0, x1 = M, W - M
        _card(canvas, (x0, y, x1, y + card_h), radius=24)

        # chap tomondagi accent chiziq
        draw.rounded_rectangle([x0 + 24, y + 22, x0 + 30, y + card_h - 22],
                               radius=3, fill=(234, 88, 12, 255))
        draw.text((x0 + 48, y + 24), "BAYRAM KUNLARI", font=_font(18, "bold"),
                  fill=(194, 65, 12))

        ry = y + 58
        for d, h in hol:
            delta = (d - today).days
            if delta == 0:
                tag, tag_fg, tag_bg = "BUGUN", (255, 255, 255), (234, 88, 12)
            elif delta > 0:
                tag = f"{delta} kundan keyin"
                tag_fg, tag_bg = (194, 65, 12), (255, 237, 213)
            else:
                tag = f"{-delta} kun oldin"
                tag_fg, tag_bg = MUTED, (241, 245, 249)

            draw.ellipse([x0 + 50, ry + 7, x0 + 58, ry + 15],
                         fill=(234, 88, 12, 255))

            label = f"{d.day}-{MONTHS[d.month - 1]} — {h.name}"
            if h.since:
                label += f" · {d.year - h.since} yil"
            max_w = (x1 - 24) - (x0 + 70) - 132
            label, f_lab = _fit(draw, label, 18, max_w, "semibold")
            draw.text((x0 + 70, ry), label, font=f_lab, fill=INK)

            _pill(draw, x1 - 24, ry - 2, tag, _font(13, "semibold"),
                  tag_fg, tag_bg, pad_x=10, height=26)
            ry += 34

        y += card_h

    # ---------------- Footer ----------------
    fy = y + 6
    left_txt = "@sst_jadval_bot"
    right_txt = f"har kuni {read_env('REMIND_TIME', '22:30')} da eslatma"
    lw = draw.textlength(left_txt, font=f_foot_b)
    rw = draw.textlength(right_txt, font=f_foot)
    dot = "  ·  "
    dw = draw.textlength(dot, font=f_foot)
    total = lw + dw + rw
    start_x = (W - total) / 2
    draw.text((start_x, fy), left_txt, font=f_foot_b, fill=FAINT)
    draw.text((start_x + lw, fy), dot, font=f_foot, fill=FAINT)
    draw.text((start_x + lw + dw, fy), right_txt, font=f_foot, fill=FAINT)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, "PNG", optimize=True)
    return out_path


if __name__ == "__main__":
    path = render_week_image()
    print(path, path.stat().st_size, "bayt")
