# -*- coding: utf-8 -*-
"""
Сборка защитной презентации (.pptx) по проекту
«Гравитационная симуляция N тел + ML-предсказание + визуализация».

Структура (по ТЗ): проблема -> формулы расчёта -> асимптотика O(N^2) ->
наш проект (3 этапа, этап 1 расчёты) -> ML (рабочий метод, подробно) ->
визуализация -> вывод. Только чистый результат, формулы есть, кода почти нет.

Контент взят из presentation/*.md. Графики строятся из CSV.
"""
from __future__ import annotations

import csv
import glob
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
GRAPHS = HERE / "graphs"
GRAPHS.mkdir(exist_ok=True)
SHOTS = HERE / "screenshots"

# ---------- палитра (тёмный космос) ----------
BG      = RGBColor(0x0A, 0x0E, 0x1A)   # глубокий тёмно-синий фон
PANEL   = RGBColor(0x12, 0x18, 0x2B)   # панель чуть светлее
WHITE   = RGBColor(0xF5, 0xF7, 0xFA)
BODY    = RGBColor(0xC9, 0xD2, 0xE0)
MUTED   = RGBColor(0x8A, 0x93, 0xA8)
CYAN    = RGBColor(0x4F, 0xD1, 0xE0)   # ML-призрак
AMBER   = RGBColor(0xFF, 0xC8, 0x57)   # звезда
GREEN   = RGBColor(0x6B, 0xE0, 0xA0)
RED     = RGBColor(0xFF, 0x6B, 0x6B)

H_FONT = "Segoe UI Semibold"
B_FONT = "Segoe UI"
M_FONT = "Consolas"   # для формул

CY_HEX, AM_HEX, BG_HEX = "#4FD1E0", "#FFC857", "#0A0E1A"
GRID_HEX, TXT_HEX = "#2A3550", "#C9D2E0"


# =================== ГРАФИКИ ===================
def _style_ax(ax, title, xlabel, ylabel):
    ax.set_facecolor("none")
    ax.set_title(title, color=TXT_HEX, fontsize=15, pad=12, weight="bold")
    ax.set_xlabel(xlabel, color=TXT_HEX, fontsize=12)
    ax.set_ylabel(ylabel, color=TXT_HEX, fontsize=12)
    ax.tick_params(colors=TXT_HEX, labelsize=11)
    for s in ax.spines.values():
        s.set_color(GRID_HEX)
    ax.grid(True, color=GRID_HEX, alpha=0.5, linewidth=0.7)


def graph_nsquared():
    n = np.arange(2, 25)
    pairs = n * (n - 1) / 2
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=150)
    fig.patch.set_facecolor(BG_HEX)
    ax.plot(n, pairs, color=AM_HEX, lw=3, marker="o", ms=4, label="число пар тел  ~ N²/2")
    _style_ax(ax, "Стоимость одного шага растёт как O(N²)",
              "число тел N", "взаимодействий на шаг")
    ax.legend(facecolor=PANEL.__str__() if False else "#12182B",
              edgecolor=GRID_HEX, labelcolor=TXT_HEX, fontsize=11)
    fig.tight_layout()
    out = GRAPHS / "nsquared.png"
    fig.savefig(out, facecolor=BG_HEX); plt.close(fig)
    return out


def graph_speedup():
    rows = list(csv.DictReader(open(HERE / "speed_vs_bodies.csv", encoding="utf-8")))
    n   = [int(r["bodies"]) for r in rows]
    sp  = [float(r["speedup"]) for r in rows]
    ph  = [float(r["phys_ms_50steps"]) for r in rows]
    ml  = [float(r["ml_ms_per_jump"]) for r in rows]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.6, 4.4), dpi=150)
    fig.patch.set_facecolor(BG_HEX)
    # слева: ускорение
    a1.plot(n, sp, color=CY_HEX, lw=3, marker="o", ms=5)
    _style_ax(a1, "Ускорение ML относительно физики", "число тел N", "во сколько раз быстрее")
    for x, y in zip(n, sp):
        if x in (2, 8, 14):
            a1.annotate(f"{y:.0f}×", (x, y), color=WHITE.__str__() if False else "#F5F7FA",
                        fontsize=11, weight="bold", xytext=(4, -14), textcoords="offset points")
    # справа: время
    a2.plot(n, ph, color=AM_HEX, lw=3, marker="o", ms=5, label="физика, 50 шагов  (O(N²))")
    a2.plot(n, ml, color=CY_HEX, lw=3, marker="s", ms=5, label="ML, один прыжок  (~const)")
    _style_ax(a2, "Время: физика растёт, ML почти постоянно", "число тел N", "время, мс")
    a2.legend(facecolor="#12182B", edgecolor=GRID_HEX, labelcolor=TXT_HEX, fontsize=10)
    fig.tight_layout()
    out = GRAPHS / "speedup.png"
    fig.savefig(out, facecolor=BG_HEX); plt.close(fig)
    return out


def graph_error_jump():
    rows = [r for r in csv.DictReader(open(HERE / "error_vs_jump.csv", encoding="utf-8"))
            if r["scenario"] == "regular_004"]
    J  = [int(r["jump_J"]) for r in rows]
    er = [float(r["error_pct"]) for r in rows]
    sp = [float(r["speedup"]) for r in rows]
    fig, ax = plt.subplots(figsize=(7.6, 4.4), dpi=150)
    fig.patch.set_facecolor(BG_HEX)
    ax.plot(J, er, color=CY_HEX, lw=3, marker="o", ms=4)
    _style_ax(ax, "Размер прыжка J — ручка «скорость ↔ точность»",
              "размер прыжка J (шагов за одно предсказание)", "ошибка траектории, %")
    ax.set_xscale("log")
    ax2 = ax.twinx()
    ax2.plot(J, sp, color=AM_HEX, lw=2, ls="--", marker="^", ms=4, alpha=0.9)
    ax2.set_ylabel("ускорение, ×", color=AM_HEX, fontsize=12)
    ax2.tick_params(colors=AM_HEX, labelsize=11)
    for s in ax2.spines.values():
        s.set_color(GRID_HEX)
    ax.annotate("J=50: 0.9% / 4×", (50, 0.9), color="#F5F7FA", fontsize=11, weight="bold",
                xytext=(8, 18), textcoords="offset points",
                arrowprops=dict(color=CY_HEX, arrowstyle="->"))
    fig.tight_layout()
    out = GRAPHS / "error_jump.png"
    fig.savefig(out, facecolor=BG_HEX); plt.close(fig)
    return out


# =================== PPTX-ХЕЛПЕРЫ ===================
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]


def slide():
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    r.fill.solid(); r.fill.fore_color.rgb = BG
    r.line.fill.background()
    r.shadow.inherit = False
    s.shapes._spTree.remove(r._element); s.shapes._spTree.insert(2, r._element)
    return s


def _set_font(run, size, color, font=B_FONT, bold=False, italic=False):
    run.font.size = Pt(size); run.font.name = font
    run.font.color.rgb = color; run.font.bold = bold; run.font.italic = italic


def textbox(s, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    return tf


def para(tf, text, size, color, font=B_FONT, bold=False, italic=False,
         align=PP_ALIGN.LEFT, before=0, after=6, level=0, bullet=None, line=1.12):
    p = tf.paragraphs[0] if (len(tf.paragraphs) == 1 and not tf.paragraphs[0].runs) else tf.add_paragraph()
    p.alignment = align; p.level = level
    p.space_before = Pt(before); p.space_after = Pt(after)
    p.line_spacing = line
    if isinstance(text, str):
        text = [(text, color, bold, font, italic)]
    for seg in text:
        t, c, b, fn, it = (seg + (False,))[:5] if len(seg) >= 4 else (seg[0], seg[1], False, font, False)
        r = p.add_run(); r.text = t
        _set_font(r, size, c, fn, b, it)
    if bullet == "dot":
        _bullet(p, "•", CYAN)
    elif bullet == "none":
        _nobullet(p)
    return p


def _bullet(p, char, color):
    pPr = p._pPr if p._pPr is not None else p.get_or_add_pPr()
    bu = pPr.makeelement(qn("a:buChar"), {"char": char})
    fnt = pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"})
    clr = pPr.makeelement(qn("a:buClr"), {})
    srgb = pPr.makeelement(qn("a:srgbClr"), {"val": "%02X%02X%02X" % (color[0], color[1], color[2])})
    clr.append(srgb)
    pPr.insert(0, bu); pPr.insert(0, fnt); pPr.insert(0, clr)
    pPr.set("indent", "-228600"); pPr.set("marL", "228600")


def _nobullet(p):
    pPr = p.get_or_add_pPr()
    pPr.append(pPr.makeelement(qn("a:buNone"), {}))


def accent_bar(s, x, y, w, color=CYAN, h=0.06):
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    r.fill.solid(); r.fill.fore_color.rgb = color; r.line.fill.background()
    r.shadow.inherit = False
    return r


def panel(s, x, y, w, h, fill=PANEL, line=None):
    r = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    r.fill.solid(); r.fill.fore_color.rgb = fill
    if line:
        r.line.color.rgb = line; r.line.width = Pt(1)
    else:
        r.line.fill.background()
    r.shadow.inherit = False
    try:
        r.adjustments[0] = 0.06
    except Exception:
        pass
    return r


def kicker(s, text, color=CYAN):
    tf = textbox(s, 0.9, 0.55, 11.5, 0.4)
    para(tf, text.upper(), 13, color, font=H_FONT, bold=True, after=0)


def heading(s, text, color=WHITE, y=0.95):
    tf = textbox(s, 0.9, y, 11.6, 1.1)
    para(tf, text, 30, color, font=H_FONT, bold=True, after=0, line=1.02)
    accent_bar(s, 0.92, y + 0.92, 1.1)


def footer(s, n):
    tf = textbox(s, 0.9, 7.05, 11.5, 0.35)
    p = para(tf, "Гравитация N тел · ML-суррогат · визуализация", 9, MUTED, after=0)
    tf2 = textbox(s, 12.2, 7.05, 0.9, 0.35)
    para(tf2, str(n), 9, MUTED, align=PP_ALIGN.RIGHT, after=0)


def add_image_fit(s, path, x, y, w, h, frame=True):
    """Вписать картинку в рамку (x,y,w,h) с сохранением пропорций, по центру."""
    from PIL import Image
    try:
        iw, ih = Image.open(path).size
    except Exception:
        iw, ih = 16, 9
    ar = iw / ih; box_ar = w / h
    if ar > box_ar:
        nw = w; nh = w / ar
    else:
        nh = h; nw = h * ar
    nx = x + (w - nw) / 2; ny = y + (h - nh) / 2
    if frame:
        panel(s, x - 0.06, y - 0.06, w + 0.12, h + 0.12, fill=RGBColor(0x05, 0x07, 0x0E))
    s.shapes.add_picture(str(path), Inches(nx), Inches(ny), Inches(nw), Inches(nh))


# =================== СЛАЙДЫ ===================
def s01_title():
    s = slide()
    accent_bar(s, 0, 0, 13.333, CYAN, h=0.12)
    tf = textbox(s, 0.9, 2.0, 11.5, 2.6)
    para(tf, "Гравитационная симуляция задачи N тел", 40, WHITE, font=H_FONT, bold=True, after=4, line=1.05)
    para(tf, [("и ", BODY, False), ("ML-предсказание траекторий", CYAN, True),
              (" + визуализация", BODY, False)], 30, BODY, font=H_FONT, bold=False, after=0, line=1.05)
    tf2 = textbox(s, 0.92, 4.5, 11.5, 1.4)
    para(tf2, "Сквозной конвейер: физический расчёт (Go) → ML-суррогат (Python) → интерактивная 3D-визуализация (Unity / React)",
         16, MUTED, after=10)
    para(tf2, "‹ Авторы: укажите имена команды ›    ·    Защита проекта, 2026", 14, MUTED, italic=True, after=0)
    accent_bar(s, 0.92, 4.42, 2.0, AMBER, h=0.05)


def s02_problem():
    s = slide(); kicker(s, "Проблема · где встречается"); heading(s, "Задача N тел возникает повсюду")
    tf = textbox(s, 0.9, 2.15, 6.0, 4.4)
    para(tf, "Дана система тел с массами, координатами и скоростями. Каждое тело "
             "действует на каждое — нужно предсказать дальнейшее движение всей системы.",
         16, BODY, after=14)
    para(tf, "Один и тот же класс задач — в разных областях:", 15, WHITE, bold=True, after=10)
    for t in [
        ("Материаловедение", " — межатомные и межмолекулярные взаимодействия (молекулярная динамика) при изучении свойств материалов"),
        ("Астрофизика", " — звёздные скопления, галактики, планетные системы"),
        ("Физика плазмы / электростатика", " — ансамбли заряженных частиц"),
        ("Космонавтика", " — баллистика и расчёт манёвров"),
    ]:
        para(tf, [(t[0], CYAN, True), (t[1], BODY, False)], 14, BODY, after=8, bullet="dot")
    # правая панель — суть
    panel(s, 7.4, 2.15, 5.0, 4.2, fill=PANEL)
    tf2 = textbox(s, 7.75, 2.5, 4.3, 3.6, anchor=MSO_ANCHOR.MIDDLE)
    para(tf2, "ОБЩАЯ ЧЕРТА", 13, AMBER, font=H_FONT, bold=True, after=10)
    para(tf2, "Каждое тело взаимодействует с каждым.", 18, WHITE, bold=True, after=12, line=1.1)
    para(tf2, "Число взаимодействий растёт быстро с числом тел — и именно это делает "
              "прямой расчёт длинных траекторий дорогим.", 15, BODY, after=0, line=1.15)
    footer(s, 2)


def s03_formulas():
    s = slide(); kicker(s, "Проблема расчёта · рабочие формулы"); heading(s, "Как считается движение")
    # левая колонка — формулы в панели
    panel(s, 0.9, 2.2, 6.3, 4.4, fill=PANEL)
    tf = textbox(s, 1.2, 2.45, 5.8, 4.0)
    para(tf, "Закон всемирного тяготения Ньютона:", 14, WHITE, bold=True, after=4)
    para(tf, "F = G · m₁ · m₂ / r²", 20, AMBER, font=M_FONT, bold=True, after=12)
    para(tf, "Ускорение тела — сумма по всем остальным:", 14, WHITE, bold=True, after=4)
    para(tf, "aᵢ = G · Σⱼ mⱼ (xⱼ − xᵢ) / |xⱼ − xᵢ|³", 17, CYAN, font=M_FONT, bold=True, after=12)
    para(tf, "Аналитического решения нет → считаем численно,", 14, WHITE, bold=True, after=4)
    para(tf, "пошагово, малым шагом dt (схема velocity Verlet):", 14, WHITE, bold=True, after=6)
    para(tf, "xₙ₊₁ = xₙ + vₙ·dt + ½·aₙ·dt²", 16, BODY, font=M_FONT, after=2)
    para(tf, "vₙ₊₁ = vₙ + aₙ₊₁·dt", 16, BODY, font=M_FONT, after=0)
    # правая колонка — пояснения
    tf2 = textbox(s, 7.5, 2.3, 5.0, 4.4)
    para(tf2, "Что это значит", 15, AMBER, font=H_FONT, bold=True, after=10)
    for t in [
        "Задача N тел не имеет общего аналитического решения (классический результат механики).",
        "Поэтому траектория строится шаг за шагом: силы → ускорения → скорости → координаты.",
        "Длинный прогноз = сотни тысяч шагов (в нашем сценарии 001 — 500 000).",
        "Контроль корректности — сохранение полной энергии  E = ½Σmv² − Σ G·mᵢmⱼ/r.",
    ]:
        para(tf2, t, 14, BODY, after=10, bullet="dot", line=1.15)
    footer(s, 3)


def s04_asymptotics():
    s = slide(); kicker(s, "Проблема расчёта · в чём сложность", AMBER)
    heading(s, "Асимптотика: стоимость шага ~ O(N²)")
    tf = textbox(s, 0.9, 2.15, 5.7, 4.4)
    para(tf, "На каждом шаге сила считается для каждой пары тел:", 16, BODY, after=8)
    para(tf, "N (N − 1) / 2  пар  →  стоимость шага ∝ N²", 18, AMBER, font=M_FONT, bold=True, after=14)
    for t in [
        ("Удвоили число тел", " — вчетверо больше вычислений на шаг."),
        ("Длинная траектория", " — это O(N²) умноженное на сотни тысяч шагов."),
        ("Итог", " — прямой расчёт длинных прогнозов для больших систем вычислительно дорог."),
    ]:
        para(tf, [(t[0], CYAN, True), (t[1], BODY, False)], 14, BODY, after=10, bullet="dot")
    panel(s, 0.9, 6.05, 5.7, 0.95, fill=RGBColor(0x18, 0x14, 0x10))
    tf3 = textbox(s, 1.15, 6.18, 5.2, 0.7, anchor=MSO_ANCHOR.MIDDLE)
    para(tf3, [("Мотивация: ", AMBER, True),
               ("заменить часть дорогих расчётов быстрым ML-суррогатом.", BODY, False)],
         14, BODY, after=0, line=1.1)
    add_image_fit(s, GRAPHS / "nsquared.png", 7.0, 2.15, 5.5, 4.6)
    footer(s, 4)


def s05_pipeline():
    s = slide(); kicker(s, "Наш проект"); heading(s, "Три этапа единого конвейера")
    cards = [
        ("1", "Расчёт — физика", "Go", AMBER,
         "Точный N-body симулятор. Считает «эталонные» траектории по тем самым формулам и сохраняет их в CSV."),
        ("2", "Предсказание — ML", "Python", CYAN,
         "Физически-информированный суррогат: предсказывает движение быстрее прямого расчёта."),
        ("3", "Визуализация", "Unity / React", GREEN,
         "Показывает эталон и ML-прогноз вместе в интерактивной 3D-сцене с линией ошибки."),
    ]
    x = 0.9
    for num, title, tech, col, desc in cards:
        panel(s, x, 2.4, 3.78, 3.9, fill=PANEL)
        tf = textbox(s, x + 0.32, 2.7, 3.2, 3.4)
        para(tf, num, 40, col, font=H_FONT, bold=True, after=2)
        para(tf, title, 19, WHITE, font=H_FONT, bold=True, after=2)
        para(tf, tech, 13, col, bold=True, after=10)
        para(tf, desc, 14, BODY, after=0, line=1.18)
        x += 4.02
    tf2 = textbox(s, 0.9, 6.5, 11.5, 0.6)
    para(tf2, "Единый формат данных (CSV) между этапами → любой блок можно заменить независимо.",
         14, MUTED, italic=True, align=PP_ALIGN.CENTER, after=0)
    # стрелки между картами
    for ax_ in (4.78, 8.80):
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(ax_ - 0.06), Inches(4.1), Inches(0.32), Inches(0.4))
        a.fill.solid(); a.fill.fore_color.rgb = MUTED; a.line.fill.background(); a.shadow.inherit = False
    footer(s, 5)


def s06_stage1():
    s = slide(); kicker(s, "Этап 1 · расчёты", AMBER); heading(s, "Симулятор на Go — «генератор истины»")
    tf = textbox(s, 0.9, 2.15, 6.3, 4.6)
    para(tf, "Реализует ровно те первые формулы: попарные гравитационные силы "
             "(закон Ньютона) и velocity-Verlet интегратор.", 15, BODY, after=12)
    for t in [
        ("Softening +1e-9", " — защита от деления на ноль при сближении тел."),
        ("Нормировка масс unitMass = 1/G", " — орбиты и скорости в удобных диапазонах."),
        ("6 сценариев", " — двойная спираль, столкновение, пролёт, звезда+2 планеты, звезда+7 планет, звезда+планета+луна."),
        ("Экспорт в CSV", " — координаты, скорости, ускорения, энергия + цель next_x/y/z для ML."),
    ]:
        para(tf, [(t[0], AMBER, True), (t[1], BODY, False)], 14, BODY, after=9, bullet="dot", line=1.15)
    # панель «почему Go»
    panel(s, 7.5, 2.15, 5.0, 4.55, fill=PANEL)
    tf2 = textbox(s, 7.85, 2.45, 4.35, 4.0)
    para(tf2, "ПОЧЕМУ GO", 13, CYAN, font=H_FONT, bold=True, after=10)
    para(tf2, "Симулятор прогоняет сотни тысяч шагов с вложенным циклом O(N²).", 14, BODY, after=10, line=1.15)
    para(tf2, [("Скорость уровня C", WHITE, True), (" в тяжёлых численных циклах (компилируемый).", BODY, False)], 14, BODY, after=8, bullet="dot")
    para(tf2, [("Простота и тесты", WHITE, True), (" — строгая типизация, юнит-тесты на физику и движок.", BODY, False)], 14, BODY, after=8, bullet="dot")
    para(tf2, [("Чистая структура", WHITE, True), (" — пакеты physics / simulation / output.", BODY, False)], 14, BODY, after=0, bullet="dot")
    footer(s, 6)


def s07_correct():
    s = slide(); kicker(s, "Этап 1 · корректность", AMBER); heading(s, "Чем доказываем правильность расчёта")
    cards = [
        ("Сохранение энергии", AMBER,
         "Полная механическая энергия системы остаётся постоянной во времени — прямой признак корректных сил и интегратора."),
        ("Центр масс  m₁r₁ = m₂r₂", CYAN,
         "На данных двойной системы (001): отношение масс ≈ 1.02, отношение амплитуд ≈ 1.05 — закон подтверждается данными."),
        ("Юнит-тесты", GREEN,
         "Автоматические тесты на векторы, расчёт сил, энергию, интегратор, движок и сценарии."),
    ]
    x = 0.9
    for title, col, desc in cards:
        panel(s, x, 2.5, 3.78, 3.6, fill=PANEL)
        accent_bar(s, x + 0.32, 2.85, 0.7, col, h=0.06)
        tf = textbox(s, x + 0.32, 3.05, 3.2, 2.9)
        para(tf, title, 17, WHITE, font=H_FONT, bold=True, after=10, line=1.05)
        para(tf, desc, 14, BODY, after=0, line=1.2)
        x += 4.02
    footer(s, 7)


def s08_ml_intro():
    s = slide(); kicker(s, "Этап 2 · переход к ML"); heading(s, "Какой инструмент у нас получился")
    tf = textbox(s, 0.9, 2.15, 6.2, 4.5)
    para(tf, [("Физически-информированный суррогат «большими прыжками».", WHITE, True)], 18, WHITE, after=12, line=1.1)
    para(tf, "Модель предсказывает траекторию не по одному шагу, а сразу на J шагов вперёд "
             "за одно вычисление — и делает это автономно (каждый прыжок из своей же предыдущей точки).",
         15, BODY, after=12, line=1.18)
    para(tf, "Ключевая идея — соединить физику и ML:", 15, WHITE, bold=True, after=8)
    para(tf, [("дешёвая физическая база", AMBER, True), ("  +  ", BODY, False),
              ("выученная ML-поправка", CYAN, True)], 16, BODY, after=10, bullet="dot")
    para(tf, "База всегда двигает тело по инерции; ML добавляет лишь поправку на кривизну орбиты, "
             "которую база теряет.", 15, BODY, after=0, line=1.18)
    # результат-бейджи
    panel(s, 7.4, 2.3, 5.0, 4.2, fill=PANEL)
    tf2 = textbox(s, 7.75, 2.6, 4.35, 3.7, anchor=MSO_ANCHOR.MIDDLE)
    para(tf2, "ЧТО ЭТО ДАЁТ", 13, GREEN, font=H_FONT, bold=True, after=12)
    for big, small in [("0–2 %", "ошибка на всей траектории (автономно)"),
                       ("до 87×", "быстрее прямого расчёта на больших системах"),
                       ("стабильно", "тела не «замирают» и не «взрываются»")]:
        para(tf2, [(big + "   ", CYAN, True), (small, BODY, False)], 16, BODY, after=12, line=1.1)
    footer(s, 8)


def s09_ml_method():
    s = slide(); kicker(s, "Этап 2 · основной метод"); heading(s, "Метод: поправка над физической базой")
    # формулы слева
    panel(s, 0.9, 2.2, 6.3, 4.5, fill=PANEL)
    tf = textbox(s, 1.2, 2.45, 5.8, 4.1)
    para(tf, "1 · Физическая база прыжка на время Δt = J·dt:", 14, WHITE, bold=True, after=4)
    para(tf, "base_x = x + v·Δt + ½·a·Δt²", 16, AMBER, font=M_FONT, bold=True, after=2)
    para(tf, "base_v = v + a·Δt", 16, AMBER, font=M_FONT, bold=True, after=10)
    para(tf, "2 · ML предсказывает поправку r к базе:", 14, WHITE, bold=True, after=4)
    para(tf, "x′ = base_x + r_x      v′ = base_v + r_v", 16, CYAN, font=M_FONT, bold=True, after=10)
    para(tf, "3 · Обучение — на парах «состояние s → s+J»,", 14, WHITE, bold=True, after=2)
    para(tf, "    цель = поправка  r* = real(s+J) − base(s)", 14, BODY, font=M_FONT, after=10)
    para(tf, "4 · Ускорение пересчитывается из положений:", 14, WHITE, bold=True, after=2)
    para(tf, "aᵢ = G·Σⱼ mⱼ(xⱼ−xᵢ)/|xⱼ−xᵢ|³", 15, BODY, font=M_FONT, after=0)
    # пояснения справа
    tf2 = textbox(s, 7.5, 2.3, 5.0, 4.5)
    para(tf2, "Детали метода", 15, AMBER, font=H_FONT, bold=True, after=10)
    for t in [
        ("Модель — KNN (k=1)", " над нормированными признаками [тело, масса, x, v, a]: возвращает реальную поправку, поэтому не «взрывается»."),
        ("Автономный rollout", " — цепочка прыжков, каждый из своего же предсказанного состояния, без подглядывания в истину."),
        ("Размер прыжка J = 50", " — малый Δt → база точна → поправка крошечная."),
        ("Признаки восстанавливаются", " на каждом прыжке детерминированной физикой."),
    ]:
        para(tf2, [(t[0], CYAN, True), (t[1], BODY, False)], 13.5, BODY, after=9, bullet="dot", line=1.15)
    footer(s, 9)


def s10_ml_accuracy():
    s = slide(); kicker(s, "Этап 2 · результат · точность", GREEN); heading(s, "Точность: 0–2 % на регулярных орбитах")
    # таблица
    rows = [
        ("Сценарий", "Ошибка (автономно)", None),
        ("Пролёт массивного тела", "0.00 %", GREEN),
        ("Звезда + 7 планет", "0.11 %", GREEN),
        ("Двойная спираль", "0.30 %", GREEN),
        ("Звезда + 2 планеты", "0.83 %", GREEN),
        ("Звезда + планета + луна", "2.37 %", AMBER),
        ("Столкновение (хаос)", "≈ 2 % и растёт", RED),
    ]
    y = 2.35; x = 0.9; w1, w2 = 4.3, 2.9
    for i, (a, b, col) in enumerate(rows):
        head = (col is None)
        fill = RGBColor(0x1A, 0x22, 0x38) if head else (PANEL if i % 2 else RGBColor(0x0E, 0x14, 0x24))
        panel(s, x, y, w1 + w2, 0.56, fill=fill)
        tf = textbox(s, x + 0.25, y + 0.06, w1, 0.46, anchor=MSO_ANCHOR.MIDDLE)
        para(tf, a, 14, WHITE if head else BODY, bold=head, after=0)
        tf2 = textbox(s, x + w1 + 0.1, y + 0.06, w2, 0.46, anchor=MSO_ANCHOR.MIDDLE)
        para(tf2, b, 14, (MUTED if head else (col or BODY)), bold=not head, after=0)
        y += 0.6
    # правая колонка — вклад ML
    panel(s, 8.6, 2.35, 3.9, 4.0, fill=PANEL)
    tf3 = textbox(s, 8.9, 2.65, 3.35, 3.5)
    para(tf3, "ВКЛАД ML ИЗМЕРИМ", 13, CYAN, font=H_FONT, bold=True, after=12)
    para(tf3, [("76 %", RED, True), ("\nошибка без поправки\n(одна голая база улетает)", BODY, False)], 15, BODY, after=14, line=1.15)
    para(tf3, [("0.47 %", GREEN, True), ("\nс ML-поправкой —\nулучшение в ~160×", BODY, False)], 15, BODY, after=12, line=1.15)
    para(tf3, "Вывод: точно на регулярной динамике, хаос (столкновения) принципиально непредсказуем.",
         12.5, MUTED, italic=True, after=0, line=1.15)
    footer(s, 10)


def s11_ml_speed():
    s = slide(); kicker(s, "Этап 2 · результат · скорость", GREEN); heading(s, "Скорость: ML обходит барьер O(N²)")
    add_image_fit(s, GRAPHS / "speedup.png", 0.9, 2.2, 7.4, 3.3, frame=True)
    add_image_fit(s, GRAPHS / "error_jump.png", 0.9, 5.65, 7.4, 1.6, frame=False)
    panel(s, 8.7, 2.2, 3.8, 5.05, fill=PANEL)
    tf = textbox(s, 9.0, 2.5, 3.25, 4.5)
    para(tf, "ГЛАВНОЕ", 13, AMBER, font=H_FONT, bold=True, after=12)
    for t in [
        ("Прыжок ML ~0.45 мс", " — почти не зависит от числа тел."),
        ("Физика растёт O(N²)", " — а ML почти постоянна."),
        ("Ускорение 4× → 87×", " при росте системы с 2 до 14 тел."),
        ("J — ручка", " «скорость ↔ точность»: больше прыжок — быстрее, но менее точно."),
    ]:
        para(tf, [(t[0], CYAN, True), (t[1], BODY, False)], 13.5, BODY, after=11, bullet="dot", line=1.18)
    footer(s, 11)


def s12_viz():
    s = slide(); kicker(s, "Этап 3 · визуализация", GREEN); heading(s, "Unity 6: эталон и ML-прогноз вместе")
    tf = textbox(s, 0.9, 2.2, 5.2, 4.6)
    for t in [
        ("Два тела на экране", " — реальное (белое) и ML-«призрак» (голубой), между ними линия ошибки."),
        ("Автообнаружение сценариев", " — достаточно положить новый CSV в папку."),
        ("Размер тел по массе", " с защитой орбит (луна остаётся видимой возле планеты)."),
        ("HUD", " — пауза, перемотка, скорость, слои: реальные тела / ML / траектории."),
        ("Постобработка", " — Bloom, ACES-тонмаппинг, виньетка; камера-орбита."),
    ]:
        para(tf, [(t[0], GREEN, True), (t[1], BODY, False)], 14, BODY, after=10, bullet="dot", line=1.15)
    para(tf, "Почему Unity: зрелый 3D-движок, постобработка «из коробки», "
             "кроссплатформенная сборка; для быстрого просмотра есть лёгкая React-версия.",
         12.5, MUTED, italic=True, after=0, line=1.18)
    shot = sorted(glob.glob(str(SHOTS / "*.png")))
    if shot:
        add_image_fit(s, shot[4], 6.5, 2.2, 6.0, 4.7)  # звезда+7 планет (hero)
    footer(s, 12)


def s13_gallery():
    s = slide(); kicker(s, "Этап 3 · визуализация", GREEN); heading(s, "Что видно в сцене")
    shots = sorted(glob.glob(str(SHOTS / "*.png")))
    pick = [(shots[1], "Двойная спираль: реальное (белое) и ML-призрак (голубой) идут рядом"),
            (shots[3], "Звезда + планеты: полные орбиты-траектории прогноза и эталона"),
            (shots[5], "Пролёт массивного тела: ML повторяет траекторию почти точно")]
    x = 0.9
    for path, cap in pick:
        add_image_fit(s, path, x, 2.3, 3.78, 3.2, frame=True)
        tf = textbox(s, x, 5.65, 3.78, 1.2)
        para(tf, cap, 12.5, BODY, after=0, align=PP_ALIGN.CENTER, line=1.15)
        x += 4.02
    footer(s, 13)


def s14_conclusion():
    s = slide()
    accent_bar(s, 0, 0, 13.333, CYAN, h=0.12)
    kicker(s, "Заключение"); heading(s, "Выводы")
    tf = textbox(s, 0.9, 2.2, 11.5, 4.4)
    for t in [
        ("Построен полный рабочий конвейер", " «физика → данные → ML → визуализация» на 6 сценариях, без ручного вмешательства."),
        ("Главный результат — физически-информированный ML-суррогат", ": дешёвая база + KNN-поправка. Точно (0–2 %), стабильно (без замираний) и быстрее прямого расчёта."),
        ("ML обходит барьер O(N²)", ": время прыжка почти не зависит от числа тел → ускорение 4× → 87× с ростом системы."),
        ("Честно показаны границы", ": на регулярных орбитах прогноз точен, на хаосе (столкновения) закономерно расходится — практически значимый вывод."),
        ("Ценность", " — демонстрационная, учебная и исследовательская: видно, где ML точен, а где физика берёт верх над статистикой."),
    ]:
        para(tf, [(t[0], CYAN, True), (t[1], BODY, False)], 16, BODY, after=14, bullet="dot", line=1.18)
    tf2 = textbox(s, 0.9, 6.75, 11.5, 0.5)
    para(tf2, "Спасибо за внимание!", 18, WHITE, font=H_FONT, bold=True, after=0)
    footer(s, 14)


def main():
    print("Графики…")
    graph_nsquared(); graph_speedup(); graph_error_jump()
    print("Слайды…")
    s01_title(); s02_problem(); s03_formulas(); s04_asymptotics(); s05_pipeline()
    s06_stage1(); s07_correct(); s08_ml_intro(); s09_ml_method(); s10_ml_accuracy()
    s11_ml_speed(); s12_viz(); s13_gallery(); s14_conclusion()
    out = HERE / "GravitySim_Presentation_FINAL.pptx"
    prs.save(out)
    print("Сохранено:", out, "| слайдов:", len(prs.slides._sldIdLst))


if __name__ == "__main__":
    main()
