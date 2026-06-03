# -*- coding: utf-8 -*-
"""Stage presentation v2 (rubric-aligned, ~15 min, with live-demo slide + speaker notes)."""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

try:
    from PIL import Image
except Exception:
    Image = None

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SA = os.path.join(REPO, "UnityVisualizer", "Assets", "StreamingAssets", "results")
IMG_TRAJ_005 = os.path.join(SA, "modulation", "005_sun_seven_planets_trajectory.png")
IMG_TRAJ_001 = os.path.join(SA, "modulation", "001_binary_inward_spiral_trajectory.png")
IMG_CMP_002 = os.path.join(SA, "ml-prediction", "002_prediction_comparison.png")
IMG_CMP_006 = os.path.join(SA, "ml-prediction", "006_prediction_comparison.png")
OUT = os.path.join(HERE, "GravitySim_Presentation_v2.pptx")

BG     = RGBColor(0x0A, 0x0E, 0x1F)
CARD   = RGBColor(0x15, 0x1C, 0x38)
CARD2  = RGBColor(0x10, 0x16, 0x2D)
LINE   = RGBColor(0x2A, 0x36, 0x5A)
CYAN   = RGBColor(0x3C, 0xD5, 0xE8)
VIOLET = RGBColor(0x9B, 0x7B, 0xF0)
GOLD   = RGBColor(0xFF, 0xCB, 0x6B)
PINK   = RGBColor(0xFF, 0x6F, 0xAE)
GREEN  = RGBColor(0x46, 0xE3, 0x9A)
TEXT   = RGBColor(0xEA, 0xEE, 0xF8)
MUTED  = RGBColor(0x93, 0xA0, 0xC0)
DIM    = RGBColor(0x22, 0x30, 0x52)
HEAD = "Trebuchet MS"
BODY = "Calibri"
ACCENTS = [CYAN, GOLD, VIOLET, PINK, GREEN]

prs = Presentation()
prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
SW, SH = 13.333, 7.5
BLANK = prs.slide_layouts[6]


def slide_bg(s, color=BG):
    s.background.fill.solid(); s.background.fill.fore_color.rgb = color


def rect(s, x, y, w, h, fill=None, line=None, line_w=1.0, shape=MSO_SHAPE.RECTANGLE, radius=None):
    sp = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None: sp.fill.background()
    else: sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None: sp.line.fill.background()
    else: sp.line.color.rgb = line; sp.line.width = Pt(line_w)
    sp.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try: sp.adjustments[0] = radius
        except Exception: pass
    return sp


def oval(s, cx, cy, rx, ry, fill=None, line=None, line_w=1.0):
    sp = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx-rx), Inches(cy-ry), Inches(rx*2), Inches(ry*2))
    if fill is None: sp.fill.background()
    else: sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None: sp.line.fill.background()
    else: sp.line.color.rgb = line; sp.line.width = Pt(line_w)
    sp.shadow.inherit = False
    return sp


def text(s, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, wrap=True):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = wrap; tf.vertical_anchor = anchor
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if isinstance(para, dict):
            if para.get("space_after") is not None: p.space_after = Pt(para["space_after"])
            if para.get("space_before") is not None: p.space_before = Pt(para["space_before"])
            items = para["runs"]
        else:
            items = para
        for (txt, size, color, bold, font, italic) in items:
            r = p.add_run(); r.text = txt
            r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
            r.font.name = font; r.font.color.rgb = color
    return tb


def R(txt, size, color=TEXT, bold=False, font=BODY, italic=False):
    return (txt, size, color, bold, font, italic)


def kicker(s, x, y, txt, color=CYAN):
    oval(s, x+0.07, y+0.12, 0.07, 0.07, fill=color)
    text(s, x+0.28, y, 9, 0.3, [[R(txt.upper(), 12.5, color, True, HEAD)]])


def title_head(s, x, y, w, txt, color=TEXT, size=33):
    text(s, x, y, w, 1.0, [[R(txt, size, color, True, HEAD)]])


def page_no(s, n):
    text(s, SW-1.05, SH-0.5, 0.75, 0.3, [[R(f"{n:02d} / 14", 10.5, MUTED, False, HEAD)]], align=PP_ALIGN.RIGHT)


def notes(s, txt):
    s.notes_slide.notes_text_frame.text = txt


def img_box(s, path, x, y, maxw, maxh, frame=True):
    if not os.path.exists(path):
        rect(s, x, y, maxw, maxh, fill=CARD, line=LINE, line_w=1.0)
        return
    w, h = (1.0, 1.0)
    if Image is not None:
        try:
            with Image.open(path) as im: w, h = im.size
        except Exception: pass
    ar = w/h if h else 1.0
    dw, dh = maxw, maxw/ar
    if dh > maxh: dh = maxh; dw = maxh*ar
    px = x+(maxw-dw)/2; py = y+(maxh-dh)/2
    if frame:
        rect(s, px-0.07, py-0.07, dw+0.14, dh+0.14, fill=RGBColor(0x05,0x07,0x12), line=LINE, line_w=1.0)
    s.shapes.add_picture(path, Inches(px), Inches(py), Inches(dw), Inches(dh))


def bullet_rows(s, x, y, w, items, col, gap=0.92, hsize=15.5, dsize=12.5):
    for i, (h, d) in enumerate(items):
        yy = y + i*gap
        oval(s, x+0.06, yy+0.17, 0.075, 0.075, fill=col)
        text(s, x+0.32, yy, w-0.32, 0.4, [[R(h, hsize, TEXT, True, BODY)]])
        if d:
            text(s, x+0.32, yy+0.35, w-0.32, 0.5, [[R(d, dsize, MUTED, False, BODY)]])


# ============================================================ 1 — Title
s = prs.slides.add_slide(BLANK); slide_bg(s)
mcx, mcy = 9.9, 2.6
for rr in (2.95, 2.2, 1.45):
    oval(s, mcx, mcy, rr, rr*0.6, line=DIM, line_w=1.3)
oval(s, mcx, mcy, 0.34, 0.34, fill=GOLD)
oval(s, mcx, mcy, 0.55, 0.55, line=GOLD, line_w=1.0)
oval(s, mcx+2.2, mcy-0.02, 0.13, 0.13, fill=CYAN)
oval(s, mcx-1.45, mcy+0.5, 0.09, 0.09, fill=PINK)
oval(s, mcx+1.1, mcy+0.74, 0.08, 0.08, fill=VIOLET)
kicker(s, 0.9, 1.0, "Питч-сессия проекта · ≈ 15 минут", CYAN)
text(s, 0.9, 1.5, 11.6, 2.6, [
    [R("Гравитационная симуляция", 48, TEXT, True, HEAD)],
    [R("и ML-предсказание траекторий", 48, CYAN, True, HEAD)],
])
text(s, 0.9, 4.35, 9.6, 0.9, [
    [R("Физическая N-body модель · машинное обучение на траекториях ·", 16.5, MUTED, False, BODY)],
    [R("интерактивная 3D-визуализация прогноза против реальности", 16.5, MUTED, False, BODY)],
])
rect(s, 0.92, 6.0, 0.5, 0.06, fill=CYAN)
text(s, 0.9, 6.25, 11.5, 0.4, [[R("Go (симулятор)   ·   Python / scikit-learn (ML)   ·   Unity 6 / C#   ·   React (web)", 13, MUTED, False, HEAD)]])
notes(s, "[~30 c] Приветствие и крючок. Одной фразой: «Мы научили модель предсказывать движение планет и звёзд и сразу показываем, где она права, а где ошибается». Назвать команду и роли. Сказать план: задача → физика → как сделано → демо → выводы.")

# ============================================================ 2 — Problem statement
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Постановка задачи · связь с теорией")
title_head(s, 0.9, 1.0, 11, "Что и зачем мы решаем")
# Given / Find / Estimate cards
cards = [
    ("ДАНО", "Система из N тел: массы, начальные координаты и скорости.", CYAN),
    ("НАЙТИ", "Дальнейшее движение тел и его ML-предсказание.", GOLD),
    ("ОЦЕНИТЬ", "Насколько точно прогноз совпадает с эталоном.", VIOLET),
]
cw, ch, gap = 3.78, 1.95, 0.4
x0 = 0.9; y0 = 2.2
for i, (h, d, col) in enumerate(cards):
    x = x0 + i*(cw+gap)
    rect(s, x, y0, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    rect(s, x, y0, cw, 0.5, fill=CARD2, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    text(s, x+0.3, y0+0.08, cw-0.6, 0.45, [[R(h, 15, col, True, HEAD)]])
    text(s, x+0.3, y0+0.72, cw-0.6, 1.1, [[R(d, 13.5, TEXT, False, BODY)]])
text(s, 0.9, 4.7, 11.5, 1.6, [
    {"runs": [R("Связь с теорией: ", 15.5, CYAN, True, BODY),
              R("это классическая ", 15.5, TEXT),
              R("задача N тел", 15.5, TEXT, True),
              R(" в ньютоновской механике — у неё нет общего аналитического решения, поэтому движение считают численно, а предсказание становится содержательной задачей для машинного обучения.", 15.5, TEXT)]},
])
page_no(s, 2)
notes(s, "[~60 c] Чётко проговорить постановку: дано / найти / оценить. Подчеркнуть связь с теорией — задача N тел, нет аналитического решения (это ключ к актуальности на следующем слайде). Не углубляться в формулы здесь — они дальше.")

# ============================================================ 3 — Goals & relevance
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Цели и актуальность", GOLD)
title_head(s, 0.9, 1.0, 11, "Почему это важно")
text(s, 0.9, 2.0, 7.3, 3.4, [
    {"runs": [R("Цель — ", 16, TEXT, True), R("построить полный конвейер «физика → данные → ML → визуализация» и честно оценить, насколько модель воспроизводит динамику.", 16, TEXT)], "space_after": 14},
    {"runs": [R("Актуальность:", 15, GOLD, True)], "space_after": 6},
    {"runs": [R("задача N тел вычислительно дорога → быстрые ML-суррогаты — востребованное направление;", 14, MUTED)], "space_after": 4},
    {"runs": [R("проект показывает реальные границы ML на физике: где точно, а где нет;", 14, MUTED)], "space_after": 4},
    {"runs": [R("наглядная демонстрация законов гравитации — учебная ценность.", 14, MUTED)]},
])
stats = [("6", "сценариев систем", CYAN), ("до 8", "тел в системе", GOLD), ("10 000", "точек на траекторию", VIOLET)]
for i, (big, lab, col) in enumerate(stats):
    yy = 2.0 + i*1.15
    rect(s, 8.55, yy, 3.85, 1.0, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
    rect(s, 8.55, yy, 0.08, 1.0, fill=col)
    text(s, 8.9, yy, 1.7, 1.0, [[R(big, 28, col, True, HEAD)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 10.5, yy, 1.8, 1.0, [[R(lab, 13.5, TEXT, False, BODY)]], anchor=MSO_ANCHOR.MIDDLE)
page_no(s, 3)
notes(s, "[~60 c] Главный аргумент актуальности: N тел не решается аналитически и дорого считается → ML как суррогат. Второй аргумент — мы честно показываем границы метода. Числа справа — масштаб работы. Перейти к физике.")

# ============================================================ 4 — Physics
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Физическая основа", CYAN)
title_head(s, 0.9, 1.0, 11, "Физика, на которой всё держится")
phys = [
    ("Закон тяготения Ньютона", "F = G·m₁·m₂ / r²  — сила притяжения пары тел", CYAN),
    ("Задача N тел", "ускорение тела = сумма сил всех остальных", GOLD),
    ("Центр масс (барицентр)", "амплитуда движения ∝ 1/масса", VIOLET),
    ("Энергия системы", "полная энергия сохраняется → контроль точности", GREEN),
    ("Численное интегрирование", "пошаговый расчёт с малым dt", PINK),
    ("Хаотичность", "чувствительность к начальным условиям", CYAN),
]
cw, ch, gx, gy = 3.78, 1.5, 0.34, 0.32
x0, y0 = 0.9, 2.1
for i, (h, d, col) in enumerate(phys):
    r, c = divmod(i, 3)
    x = x0 + c*(cw+gx); y = y0 + r*(ch+gy)
    rect(s, x, y, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.07)
    oval(s, x+0.42, y+0.45, 0.12, 0.12, fill=col)
    text(s, x+0.72, y+0.22, cw-0.9, 0.5, [[R(h, 14, TEXT, True, BODY)]])
    text(s, x+0.3, y+0.78, cw-0.55, 0.6, [[R(d, 11.5, MUTED, False, BODY)]])
page_no(s, 4)
notes(s, "[~75 c] Пробежать по 6 понятиям, но задержаться на двух, которые проверяем дальше: (1) центр масс — тяжёлое тело движется меньше; (2) сохранение энергии — наш критерий корректности. Хаотичность — почему ML тяжело на столкновениях. Это «связь с теорией» для жюри.")

# ============================================================ 5 — Architecture
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Архитектура")
title_head(s, 0.9, 1.0, 11, "Три модуля — один конвейер")
stages = [
    ("01", "Симуляция", "Go", "N-body движок. Точные траектории → CSV.", CYAN),
    ("02", "ML-модель", "Python", "Обучение на траекториях, rollout-прогноз.", GOLD),
    ("03", "Визуализация", "Unity / Web", "Прогноз и эталон вместе, интерактивно.", VIOLET),
]
cw, ch, gap = 3.7, 3.0, 0.55
x0 = (SW - (cw*3+gap*2))/2; y0 = 2.4
for i, (num, t1, t2, desc, col) in enumerate(stages):
    x = x0 + i*(cw+gap)
    rect(s, x, y0, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    oval(s, x+0.65, y0+0.72, 0.42, 0.42, line=col, line_w=1.6)
    text(s, x+0.23, y0+0.34, 0.84, 0.78, [[R(num, 19, col, True, HEAD)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x+0.35, y0+1.28, cw-0.7, 0.5, [[R(t1, 20, TEXT, True, HEAD)]])
    text(s, x+0.35, y0+1.75, cw-0.7, 0.35, [[R(t2, 13, col, True, HEAD)]])
    text(s, x+0.35, y0+2.15, cw-0.7, 0.8, [[R(desc, 12.5, MUTED, False, BODY)]])
    if i < 2:
        text(s, x+cw+0.02, y0+ch/2-0.35, gap-0.04, 0.7, [[R("→", 26, MUTED, True, HEAD)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.9, 6.0, 11.5, 0.5, [[R("Единый формат данных между этапами — любой модуль можно заменить независимо.", 13, MUTED, False, BODY, True)]], align=PP_ALIGN.CENTER)
page_no(s, 5)
notes(s, "[~45 c] Показать общую картину пайплайна перед детализацией. Подчеркнуть модульность: ML заменяли — визуализация не пострадала. Дальше — по одному этапу.")

# ============================================================ 6 — Stage 1 sim
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Этап 1 · Симуляция", CYAN)
title_head(s, 0.9, 1.0, 8, "Физический движок на Go")
bullet_rows(s, 1.0, 2.0, 6.6, [
    ("Гравитационная N-body модель", "взаимное притяжение, силы и энергия"),
    ("Численное интегрирование", "положение, скорость, ускорение по шагам"),
    ("Экспорт траекторий в CSV", "эталон для обучения и сравнения"),
    ("Покрытие юнит-тестами", "силы, энергия, интегратор, сценарии"),
], CYAN)
img_box(s, IMG_TRAJ_005, 7.95, 1.95, 4.7, 4.55)
text(s, 7.95, 6.58, 4.7, 0.35, [[R("«Звезда + 7 планет» — реальные орбиты из симулятора", 11.5, MUTED, False, BODY, True)]], align=PP_ALIGN.CENTER)
page_no(s, 6)
notes(s, "[~60 c] Этап 1: на Go, чистая архитектура (пакеты physics / simulation / output). Главное для жюри по «корректности»: есть юнит-тесты и контроль энергии. Справа — реальный результат симулятора. 6 сценариев — на следующем слайде.")

# ============================================================ 7 — Scenarios
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Сценарии")
title_head(s, 0.9, 1.0, 11, "Шесть гравитационных систем")
scen = [
    ("001", "Binary Inward Spiral", "2 тела"), ("002", "Binary Collision", "2 тела"),
    ("003", "Massive Flyby", "3 тела"), ("004", "Sun + Two Planets", "3 тела"),
    ("005", "Sun + Seven Planets", "8 тел"), ("006", "Sun + Planet + Moon", "3 тела"),
]
descs = ["двойная система, сходящаяся по спирали", "сближение и столкновение — хаос",
         "пролёт массивного возмущающего тела", "звезда и две планеты на орбитах",
         "мини «солнечная система»", "планета с луной вокруг звезды"]
cw, ch, gx, gy = 3.78, 1.62, 0.34, 0.32
x0, y0 = 0.9, 2.1
for i, ((code, name, bodies), desc) in enumerate(zip(scen, descs)):
    r, c = divmod(i, 3)
    x = x0 + c*(cw+gx); y = y0 + r*(ch+gy)
    col = ACCENTS[i % len(ACCENTS)]
    rect(s, x, y, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.07)
    text(s, x+0.28, y+0.2, 1.4, 0.5, [[R(code, 20, col, True, HEAD)]])
    rect(s, x+cw-1.42, y+0.26, 1.15, 0.4, fill=CARD2, line=col, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, x+cw-1.42, y+0.27, 1.15, 0.38, [[R(bodies, 11.5, col, True, HEAD)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x+0.28, y+0.68, cw-0.5, 0.4, [[R(name, 14.5, TEXT, True, BODY)]])
    text(s, x+0.28, y+1.04, cw-0.5, 0.5, [[R(desc, 11.5, MUTED, False, BODY)]])
page_no(s, 7)
notes(s, "[~40 c] Быстро: от простого (двойная система) к сложному (8 тел) и к разным масштабам (планета+луна). Отметить, что среди них есть и хаотичный кейс (002 столкновение) — он понадобится в выводах.")

# ============================================================ 8 — Stage 2 ML
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Этап 2 · Машинное обучение", GOLD)
title_head(s, 0.9, 1.0, 11, "Как модель предсказывает траектории")
text(s, 0.9, 2.0, 11.5, 0.6, [[
    R("Подход: ", 16, GOLD, True), R("предсказываем следующий шаг (Δ-смещение) → авторегрессионно «прокатываем» (rollout) всю траекторию.", 16, TEXT)]])
cw, ch, y0 = 5.75, 3.0, 2.85
rect(s, 0.9, y0, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 1.25, y0+0.25, cw-0.6, 0.4, [[R("Сравниваемые модели", 16, GOLD, True, HEAD)]])
for i, m in enumerate(["velocity baseline — экстраполяция по скорости", "ridge / polynomial-ridge по Δ", "mean-Δ по сценарию и телу (базлайн)", "автоматический выбор лучшей модели"]):
    yy = y0+0.85+i*0.5; oval(s, 1.4, yy+0.12, 0.06, 0.06, fill=GOLD)
    text(s, 1.65, yy, cw-1.0, 0.4, [[R(m, 13.5, TEXT, False, BODY)]])
rect(s, 7.0, y0, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 7.35, y0+0.25, cw-0.6, 0.4, [[R("Технологии и артефакты", 16, CYAN, True, HEAD)]])
for i, m in enumerate(["scikit-learn · pandas · numpy", "обученная модель + метрики (JSON)", "rollout-предсказания в CSV", "общий формат данных для визуализаций"]):
    yy = y0+0.85+i*0.5; oval(s, 7.5, yy+0.12, 0.06, 0.06, fill=CYAN)
    text(s, 7.75, yy, cw-1.0, 0.4, [[R(m, 13.5, TEXT, False, BODY)]])
page_no(s, 8)
notes(s, "[~75 c] Объяснить идею rollout простыми словами: предсказываем шажок вперёд, потом кормим прогноз обратно. Сравнили несколько моделей и выбрали лучшую — это про обоснованность. Метрики и валидацию — на отдельном слайде «Корректность».")

# ============================================================ 9 — Stage 3 viz
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Этап 3 · Визуализация", VIOLET)
title_head(s, 0.9, 1.0, 8, "Интерактивная 3D-сцена (Unity)")
bullet_rows(s, 1.0, 1.95, 6.6, [
    ("Реальные тела + ML-прогноз вместе", "цветовое различие, линия ошибки"),
    ("Переключатели Real / ML / Paths", "слои включаются на лету"),
    ("Полные траектории и следы", "виден весь путь тела"),
    ("Размер тел по массе", "звезда крупная, луна видна у планеты"),
    ("Bloom и постобработка", "авто-загрузка сценариев из CSV"),
], VIOLET, gap=0.9)
img_box(s, IMG_CMP_002, 7.95, 1.95, 4.7, 4.55)
text(s, 7.95, 6.58, 4.7, 0.35, [[R("002: сплошная — истина, пунктир — ML-прогноз", 11.5, MUTED, False, BODY, True)]], align=PP_ALIGN.CENTER)
page_no(s, 9)
notes(s, "[~50 c] Коротко про возможности визуализатора — детально покажем в живом демо через слайд. Здесь важно: реальное и предсказанное видно одновременно, плюс линия ошибки. Картинка 002 — анонс расхождения, которое покажем вживую.")

# ============================================================ 10 — Correctness
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Корректность модели и расчётов", GREEN)
title_head(s, 0.9, 1.0, 11, "Как мы проверяли, что всё правильно")
# left: physical correctness
rect(s, 0.9, 2.05, 5.7, 4.3, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 1.25, 2.3, 5.1, 0.4, [[R("Физическая корректность", 16, GREEN, True, HEAD)]])
for i, m in enumerate([
    ("Сохранение энергии", "полная энергия постоянна во времени"),
    ("Юнит-тесты движка", "силы, энергия, интегратор, векторы"),
    ("Проверка по центру масс", "массы ≈ равны → амплитуды ≈ равны (1.02 vs 1.05)")]):
    yy = 2.85 + i*1.1
    oval(s, 1.4, yy+0.13, 0.06, 0.06, fill=GREEN)
    text(s, 1.66, yy, 4.7, 0.4, [[R(m[0], 14, TEXT, True, BODY)]])
    text(s, 1.66, yy+0.35, 4.7, 0.5, [[R(m[1], 11.5, MUTED, False, BODY)]])
# right: ML honesty
rect(s, 6.95, 2.05, 5.7, 4.3, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 7.3, 2.3, 5.1, 0.4, [[R("Честная оценка ML", 16, CYAN, True, HEAD)]])
for i, m in enumerate([
    ("Устранение утечки данных", "проверка leave-one-scenario-out"),
    ("Метрики качества", "MAE · RMSE · R² · max error"),
    ("Сравнение моделей", "выбор лучшей — не случайный результат")]):
    yy = 2.85 + i*1.1
    oval(s, 7.45, yy+0.13, 0.06, 0.06, fill=CYAN)
    text(s, 7.71, yy, 4.7, 0.4, [[R(m[0], 14, TEXT, True, BODY)]])
    text(s, 7.71, yy+0.35, 4.7, 0.5, [[R(m[1], 11.5, MUTED, False, BODY)]])
page_no(s, 10)
notes(s, "[~75 c] ВАЖНЫЙ слайд для жюри (критерий «корректность», 4 балла). Слева — физику проверяем сохранением энергии, тестами и законом центра масс (привести числа 1.02 vs 1.05). Справа — ML оцениваем честно: leave-one-scenario-out убирает утечку данных, набор метрик, сравнение моделей. Сделать на этом акцент.")

# ============================================================ 11 — LIVE DEMO
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.6, "Живая демонстрация", PINK)
title_head(s, 0.9, 0.95, 11, "Показ продукта", size=34)
# big demo frame (left)
fx, fy, fw, fh = 0.9, 2.0, 7.2, 4.5
rect(s, fx, fy, fw, fh, fill=CARD2, line=CYAN, line_w=1.8, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
# play button
pcx, pcy = fx+fw/2, fy+fh/2-0.35
oval(s, pcx, pcy, 0.62, 0.62, line=CYAN, line_w=2.2)
tri = s.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(pcx-0.17), Inches(pcy-0.24), Inches(0.42), Inches(0.48))
tri.rotation = 90; tri.fill.solid(); tri.fill.fore_color.rgb = CYAN; tri.line.fill.background(); tri.shadow.inherit = False
text(s, fx, pcy+0.75, fw, 0.5, [[R("ЖИВАЯ ДЕМОНСТРАЦИЯ UNITY-СЦЕНЫ", 16, TEXT, True, HEAD)]], align=PP_ALIGN.CENTER)
text(s, fx, pcy+1.2, fw, 0.4, [[R("реальные тела vs ML-прогноз в реальном времени", 12.5, MUTED, False, BODY, True)]], align=PP_ALIGN.CENTER)
# right: demo checklist
rect(s, 8.4, 2.0, 4.0, 4.5, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 8.7, 2.25, 3.5, 0.4, [[R("Сценарий показа", 15, PINK, True, HEAD)]])
steps = ["Запустить сценарий 005 (звезда + 7 планет)",
         "Переключатели Real / ML / Paths",
         "Показать совпадение прогноза с истиной",
         "Открыть 002 — видно расхождение ML",
         "006 — луна облетает планету",
         "Перемотка и смена скорости"]
for i, st in enumerate(steps):
    yy = 2.75 + i*0.6
    text(s, 8.7, yy, 0.3, 0.4, [[R(f"{i+1}", 12.5, PINK, True, HEAD)]])
    text(s, 9.05, yy, 3.2, 0.55, [[R(st, 12, TEXT, False, BODY)]])
page_no(s, 11)
notes(s, "[~3 мин] КУЛЬМИНАЦИЯ. Свернуть слайды, открыть собранную Unity-сцену. По чек-листу справа: 005 — красиво и точно; переключить ML/Real/Paths; затем 002 — показать, как ML уходит от истины (это иллюстрация выводов); 006 — луна. Резерв на случай сбоя: заранее открытое окно Unity или записанное видео/скриншоты (005, 002, 006). Говорить, что происходит на экране.")

# ============================================================ 12 — Results & analysis
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Результаты и анализ", GREEN)
title_head(s, 0.9, 1.0, 11, "Что показали измерения")
for i, (big, lab, col) in enumerate([("R² ≈ 0.99999", "коэффициент детерминации", GREEN), ("MAE ≈ 1.5·10⁻⁶", "средняя ошибка (1 шаг)", CYAN)]):
    yy = 2.05 + i*1.4
    rect(s, 0.9, yy, 5.2, 1.2, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    rect(s, 0.9, yy, 0.08, 1.2, fill=col)
    text(s, 1.3, yy+0.16, 4.7, 0.6, [[R(big, 26, col, True, HEAD)]])
    text(s, 1.3, yy+0.78, 4.7, 0.35, [[R(lab, 13, MUTED, False, BODY)]])
text(s, 0.9, 4.95, 5.3, 1.7, [
    {"runs": [R("Вывод 1. ", 13.5, GREEN, True), R("На гладких орбитах ML почти совпадает с истиной.", 13.5, TEXT)], "space_after": 6},
    {"runs": [R("Вывод 2. ", 13.5, PINK, True), R("На столкновении (002) прогноз расходится (ошибка ≈ 27) — пределы метода на хаосе.", 13.5, TEXT)]},
])
# RMSE bars
bx, by, lblw, full = 6.7, 2.15, 1.66, 3.3
text(s, bx, by-0.45, 5.4, 0.4, [[R("RMSE по моделям (меньше — лучше)", 14.5, TEXT, True, HEAD)]])
bars = [("velocity baseline", 2.59e-6, GREEN), ("polynomial-ridge", 3.60e-3, CYAN), ("ridge Δ", 3.96e-3, VIOLET), ("mean-Δ", 6.05e-3, PINK)]
mx = max(v for _, v, _ in bars)
for i, (nm, v, col) in enumerate(bars):
    yy = by + i*0.92
    text(s, bx, yy, lblw, 0.5, [[R(nm, 12, MUTED, False, BODY)]], anchor=MSO_ANCHOR.MIDDLE)
    rect(s, bx+lblw, yy+0.06, full, 0.34, fill=CARD2, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    wv = max(0.06, full*(v/mx))
    rect(s, bx+lblw, yy+0.06, wv, 0.34, fill=col, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    val = "≈0 (2.6e-6)" if v < 1e-4 else f"{v:.1e}".replace("e-0", "e-")
    text(s, bx+lblw+full+0.08, yy, 1.05, 0.46, [[R(val, 10.5, col, True, HEAD)]], anchor=MSO_ANCHOR.MIDDLE)
page_no(s, 12)
notes(s, "[~90 c] Критерий «выводы и анализ» (2 балла). Сначала числа (R², MAE) — модель очень точна на одношаговом прогнозе. График RMSE: видно, что velocity baseline практически в нуле — поэтому её выбрали. Затем два обоснованных вывода: точно на гладком, расходится на хаосе (002). Связать с хаотичностью из слайда физики.")

# ============================================================ 13 — Difficulties
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Трудности при разработке", GOLD)
title_head(s, 0.9, 1.0, 11, "Что было сложно и как решили")
diffs = [
    ("Утечка данных", "train/test на одних траекториях → нечестная точность. Решение: leave-one-scenario-out.", GOLD),
    ("Разные масштабы", "луна тонула в планете. Решение: размер с учётом ближайшего соседа.", CYAN),
    ("Объём данных", "сотни МБ > лимита GitHub. Решение: разбиение на части по манифесту.", VIOLET),
    ("Артефакты сцены", "«спицы» следов от центра, двойной ореол. Найдены и устранены.", PINK),
    ("Интеграция команды", "слияние веток, замена ML, разные форматы. Решение: адаптер + бэкап.", GREEN),
    ("Окружение", "зависимости под новый Python, кодировки, сборка Unity.", CYAN),
]
cw, ch, gx, gy = 3.78, 1.72, 0.34, 0.3
x0, y0 = 0.9, 2.1
for i, (h, d, col) in enumerate(diffs):
    r, c = divmod(i, 3)
    x = x0 + c*(cw+gx); y = y0 + r*(ch+gy)
    rect(s, x, y, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.07)
    rect(s, x, y, 0.07, ch, fill=col)
    text(s, x+0.3, y+0.18, cw-0.55, 0.4, [[R(h, 14.5, TEXT, True, BODY)]])
    text(s, x+0.3, y+0.6, cw-0.55, 1.0, [[R(d, 11.5, MUTED, False, BODY)]])
page_no(s, 13)
notes(s, "[~60 c] Не перечислять всё — выбрать 2–3 сильнейших: утечка данных (и как честно решили), разные масштабы (инженерная находка), интеграция работы команды. Показывает зрелость процесса.")

# ============================================================ 14 — Conclusions
s = prs.slides.add_slide(BLANK); slide_bg(s)
oval(s, 12.3, 6.95, 2.4, 1.5, line=DIM, line_w=1.2)
oval(s, 12.3, 6.95, 1.55, 0.97, line=DIM, line_w=1.2)
oval(s, 12.3, 6.95, 0.22, 0.22, fill=GOLD)
kicker(s, 0.9, 0.7, "Выводы и итоги")
title_head(s, 0.9, 1.05, 11, "Главное за 15 минут")
rect(s, 0.9, 2.2, 5.7, 3.9, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 1.25, 2.45, 5.0, 0.5, [[R("✓  Сделано", 17, GREEN, True, HEAD)]])
for i, m in enumerate(["сквозной конвейер физика → ML → визуализация", "честная оценка модели на 6 сценариях", "интерактивная 3D-сцена: прогноз vs истина", "браузерная версия для быстрого показа"]):
    yy = 3.1 + i*0.68; oval(s, 1.4, yy+0.13, 0.06, 0.06, fill=GREEN)
    text(s, 1.66, yy, 4.7, 0.6, [[R(m, 13, TEXT, False, BODY)]])
rect(s, 6.95, 2.2, 5.7, 3.9, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 7.3, 2.45, 5.0, 0.5, [[R("◎  Главный вывод", 17, CYAN, True, HEAD)]])
text(s, 7.3, 3.1, 5.0, 2.5, [
    {"runs": [R("ML отлично моделирует регулярную динамику (R²≈0.99999), но пасует на хаосе — столкновениях.", 14, TEXT)], "space_after": 10},
    {"runs": [R("Значит, ML-суррогат жизнеспособен как ускоритель для предсказуемых режимов — с контролем ошибки на хаотичных участках.", 13.5, MUTED)]},
])
text(s, 0.9, 6.45, 11, 0.5, [[R("Спасибо за внимание!  Готовы к вопросам.", 16, MUTED, True, HEAD, True)]])
page_no(s, 14)
notes(s, "[~60 c] Свести к одному выводу: ML силён на регулярном, слаб на хаосе — и это полезный, честный результат. Перечислить, что готово. Закончить уверенно и пригласить к вопросам. Суммарный хронометраж ≈ 15 мин (демо ~3 мин).")

prs.save(OUT)
print("saved:", OUT)
print("slides:", len(prs.slides._sldIdLst))
