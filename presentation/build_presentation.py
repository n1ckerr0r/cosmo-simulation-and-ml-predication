# -*- coding: utf-8 -*-
"""Generate the project presentation (dark cosmos theme) with python-pptx."""

import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

try:
    from PIL import Image
except Exception:
    Image = None

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SA = os.path.join(REPO, "UnityVisualizer", "Assets", "StreamingAssets", "results")
IMG_TRAJ_005 = os.path.join(SA, "modulation", "005_sun_seven_planets_trajectory.png")
IMG_CMP_002 = os.path.join(SA, "ml-prediction", "002_prediction_comparison.png")
IMG_CMP_006 = os.path.join(SA, "ml-prediction", "006_prediction_comparison.png")
OUT = os.path.join(HERE, "GravitySim_Presentation.pptx")

# ---- palette ----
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
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = 13.333, 7.5
BLANK = prs.slide_layouts[6]


def slide_bg(s, color=BG):
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = color


def rect(s, x, y, w, h, fill=None, line=None, line_w=1.0, shape=MSO_SHAPE.RECTANGLE, radius=None):
    sp = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(line_w)
    sp.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    return sp


def oval(s, cx, cy, rx, ry, fill=None, line=None, line_w=1.0):
    sp = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - rx), Inches(cy - ry),
                            Inches(rx * 2), Inches(ry * 2))
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line; sp.line.width = Pt(line_w)
    sp.shadow.inherit = False
    return sp


def text(s, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, wrap=True):
    """runs: list of paragraphs; each paragraph is list of (txt, size, color, bold, font, italic)."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    for m in (tf.margin_left, ):
        pass
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if isinstance(para, dict):
            spacing = para.get("space_after")
            if spacing is not None:
                p.space_after = Pt(spacing)
            sb = para.get("space_before")
            if sb is not None:
                p.space_before = Pt(sb)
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
    # small dot + uppercase label
    oval(s, x + 0.07, y + 0.12, 0.07, 0.07, fill=color)
    text(s, x + 0.28, y, 6, 0.3, [[R(txt.upper(), 12.5, color, True, HEAD)]])


def title_head(s, x, y, w, txt, color=TEXT):
    text(s, x, y, w, 1.0, [[R(txt, 33, color, True, HEAD)]])


def img_box(s, path, x, y, maxw, maxh, frame=True):
    if not os.path.exists(path):
        rect(s, x, y, maxw, maxh, fill=CARD, line=LINE, line_w=1.0)
        text(s, x, y + maxh/2 - 0.2, maxw, 0.4, [[R("(image)", 12, MUTED, False, BODY)]], align=PP_ALIGN.CENTER)
        return
    w, h = (1.0, 1.0)
    if Image is not None:
        try:
            with Image.open(path) as im:
                w, h = im.size
        except Exception:
            pass
    ar = w / h if h else 1.0
    dw, dh = maxw, maxw / ar
    if dh > maxh:
        dh = maxh; dw = maxh * ar
    px = x + (maxw - dw) / 2
    py = y + (maxh - dh) / 2
    if frame:
        rect(s, px - 0.07, py - 0.07, dw + 0.14, dh + 0.14, fill=RGBColor(0x05,0x07,0x12), line=LINE, line_w=1.0)
    s.shapes.add_picture(path, Inches(px), Inches(py), Inches(dw), Inches(dh))


def page_no(s, n):
    text(s, SW - 1.0, SH - 0.5, 0.7, 0.3, [[R(f"{n:02d}", 11, MUTED, False, HEAD)]], align=PP_ALIGN.RIGHT)


# ============================================================ Slide 1 — Title
s = prs.slides.add_slide(BLANK); slide_bg(s)
# orbit motif (upper center-right)
mcx, mcy = 9.7, 2.55
for rr, col in [(2.95, DIM), (2.25, DIM), (1.5, DIM)]:
    oval(s, mcx, mcy, rr, rr*0.62, line=col, line_w=1.3)
oval(s, mcx, mcy, 0.34, 0.34, fill=GOLD)               # star
oval(s, mcx, mcy, 0.55, 0.55, line=GOLD, line_w=1.0)   # corona ring
oval(s, mcx + 2.25, mcy - 0.02, 0.13, 0.13, fill=CYAN)        # planet on ring
oval(s, mcx - 1.5, mcy + 0.55, 0.09, 0.09, fill=PINK)
oval(s, mcx + 1.16, mcy + 0.78, 0.08, 0.08, fill=VIOLET)

kicker(s, 0.9, 1.05, "Космическое моделирование · ML · 3D", CYAN)
text(s, 0.9, 1.5, 11.5, 2.6, [
    [R("Гравитационная симуляция", 50, TEXT, True, HEAD)],
    [R("и ML-предсказание траекторий", 50, CYAN, True, HEAD)],
])
text(s, 0.9, 4.35, 9.5, 0.8, [
    [R("N-body модель движения тел · обучение модели на траекториях ·", 16.5, MUTED, False, BODY)],
    [R("интерактивная 3D-визуализация прогноза против реальности", 16.5, MUTED, False, BODY)],
])
rect(s, 0.92, 5.95, 0.5, 0.06, fill=CYAN)
text(s, 0.9, 6.2, 11, 0.4, [[R("Симулятор (Go)   ·   Машинное обучение (Python)   ·   Unity 6 / C#   ·   Web (React)", 13, MUTED, False, HEAD)]])

# ============================================================ Slide 2 — About
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "О проекте")
title_head(s, 0.9, 1.0, 11, "Что мы строим и зачем")
text(s, 0.9, 2.0, 7.4, 2.6, [
    {"runs": [R("Цель — ", 17, TEXT, True, BODY), R("воспроизвести движение тел под действием гравитации, ", 17, TEXT),
              R("обучить модель предсказывать их дальнейшие траектории и наглядно сравнить прогноз с «истиной».", 17, TEXT)],
     "space_after": 12},
    {"runs": [R("Полный путь данных: ", 15, MUTED, True, BODY),
              R("физический симулятор → датасеты → ML-модель → 3D/web-визуализация.", 15, MUTED)]},
])
# 3 stat callouts on the right
stats = [("6", "сценариев", CYAN), ("до 8", "тел в системе", GOLD), ("10 000", "точек на траекторию", VIOLET)]
sx, sw, gap = 8.7, 3.7, 0.0
sy = 2.0
for i, (big, lab, col) in enumerate(stats):
    yy = sy + i * 1.15
    rect(s, sx, yy, sw, 1.0, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
    rect(s, sx, yy, 0.08, 1.0, fill=col)
    text(s, sx + 0.35, yy, 1.95, 1.0, [[R(big, 30, col, True, HEAD)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, sx + 2.0, yy, sw - 2.1, 1.0, [[R(lab, 14.5, TEXT, False, BODY)]], anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.9, 5.0, 7.4, 1.6, [
    {"runs": [R("Почему это интересно: ", 14, CYAN, True, BODY),
              R("гравитационные системы хаотичны — модель должна не просто «запомнить», а уловить динамику. Визуализация сразу показывает, где прогноз точен, а где расходится.", 14, MUTED)]},
])
page_no(s, 2)

# ============================================================ Slide 3 — Architecture
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Архитектура")
title_head(s, 0.9, 1.0, 11, "Три модуля — один конвейер")
stages = [
    ("01", "Симуляция", "Go", "N-body модель гравитации. Генерирует точные траектории тел и экспортирует их в CSV.", CYAN),
    ("02", "ML-модель", "Python", "Обучается на траекториях и предсказывает дальнейшее движение тел (rollout).", GOLD),
    ("03", "Визуализация", "Unity / Web", "Показывает реальные тела и ML-прогноз вместе, в реальном времени и интерактивно.", VIOLET),
]
cw, ch, gap = 3.7, 3.0, 0.55
total = cw*3 + gap*2
x0 = (SW - total)/2
y0 = 2.35
for i, (num, t1, t2, desc, col) in enumerate(stages):
    x = x0 + i*(cw+gap)
    rect(s, x, y0, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    oval(s, x+0.65, y0+0.7, 0.42, 0.42, fill=None, line=col, line_w=1.6)
    text(s, x+0.23, y0+0.32, 0.84, 0.78, [[R(num, 19, col, True, HEAD)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x+0.35, y0+1.25, cw-0.7, 0.5, [[R(t1, 20, TEXT, True, HEAD)]])
    text(s, x+0.35, y0+1.72, cw-0.7, 0.35, [[R(t2, 13, col, True, HEAD)]])
    text(s, x+0.35, y0+2.12, cw-0.7, 0.85, [[R(desc, 12.5, MUTED, False, BODY)]])
    if i < 2:
        text(s, x+cw+0.02, y0+ch/2-0.35, gap-0.04, 0.7, [[R("→", 26, MUTED, True, HEAD)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
page_no(s, 3)

# ============================================================ Slide 4 — Simulation (Go)
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Модуль 1 · Симуляция", CYAN)
title_head(s, 0.9, 1.0, 8, "Физический движок на Go")
feats = [
    ("Гравитационная N-body модель", "взаимное притяжение всех тел, расчёт сил и энергии"),
    ("Численное интегрирование", "пошаговый расчёт положения, скорости и ускорения"),
    ("Экспорт в CSV", "полные траектории как «истина» для обучения и сравнения"),
    ("Покрытие тестами", "проверка физики: силы, энергия, интегратор, сценарии"),
]
fy = 2.05
for i, (h, d) in enumerate(feats):
    yy = fy + i*1.02
    oval(s, 1.05, yy+0.18, 0.08, 0.08, fill=CYAN)
    text(s, 1.35, yy, 6.0, 0.4, [[R(h, 15.5, TEXT, True, BODY)]])
    text(s, 1.35, yy+0.36, 6.0, 0.5, [[R(d, 12.5, MUTED, False, BODY)]])
img_box(s, IMG_TRAJ_005, 7.95, 1.95, 4.7, 4.6)
text(s, 7.95, 6.62, 4.7, 0.35, [[R("Пример: «Звезда + 7 планет», реальные орбиты", 11.5, MUTED, False, BODY, True)]], align=PP_ALIGN.CENTER)
page_no(s, 4)

# ============================================================ Slide 5 — Scenarios
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Сценарии")
title_head(s, 0.9, 1.0, 11, "Шесть гравитационных систем")
scen = [
    ("001", "Binary Inward Spiral", "2 тела", "двойная система, сходящаяся по спирали"),
    ("002", "Binary Collision", "2 тела", "сближение и столкновение — хаотичный режим"),
    ("003", "Massive Flyby", "3 тела", "пролёт массивного возмущающего тела"),
    ("004", "Sun + Two Planets", "3 тела", "звезда и две планеты на орбитах"),
    ("005", "Sun + Seven Planets", "8 тел", "мини «солнечная система»"),
    ("006", "Sun + Planet + Moon", "3 тела", "планета с луной вокруг звезды"),
]
cw, ch, gx, gy = 3.78, 1.62, 0.34, 0.32
x0 = 0.9; y0 = 2.1
for i, (code, name, bodies, desc) in enumerate(scen):
    r, c = divmod(i, 3)
    x = x0 + c*(cw+gx); y = y0 + r*(ch+gy)
    col = ACCENTS[i % len(ACCENTS)]
    rect(s, x, y, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.07)
    text(s, x+0.28, y+0.2, 1.3, 0.5, [[R(code, 20, col, True, HEAD)]])
    rect(s, x+cw-1.42, y+0.26, 1.15, 0.4, fill=CARD2, line=col, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, x+cw-1.42, y+0.27, 1.15, 0.38, [[R(bodies, 11.5, col, True, HEAD)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x+0.28, y+0.68, cw-0.5, 0.4, [[R(name, 14.5, TEXT, True, BODY)]])
    text(s, x+0.28, y+1.04, cw-0.5, 0.5, [[R(desc, 11.5, MUTED, False, BODY)]])
page_no(s, 5)

# ============================================================ Slide 6 — ML approach
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Модуль 2 · ML", GOLD)
title_head(s, 0.9, 1.0, 11, "Как модель предсказывает траектории")
# approach flow
text(s, 0.9, 2.0, 11.5, 0.5, [[
    R("Подход: ", 16, GOLD, True, BODY),
    R("предсказываем следующий шаг (Δ-смещение) → затем авторегрессионно «прокатываем» (rollout) всю траекторию.", 16, TEXT),
]])
# two cards: models / stack
cw = 5.75; ch = 3.0; y0 = 2.85
rect(s, 0.9, y0, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 1.25, y0+0.25, cw-0.6, 0.4, [[R("Сравниваемые модели", 16, GOLD, True, HEAD)]])
models = [
    "velocity baseline — экстраполяция по скорости",
    "ridge / polynomial-ridge по Δ-смещению",
    "mean-Δ по сценарию и телу (базлайн)",
    "автоматический выбор лучшей модели",
]
for i, m in enumerate(models):
    yy = y0+0.85+i*0.5
    oval(s, 1.4, yy+0.12, 0.06, 0.06, fill=GOLD)
    text(s, 1.65, yy, cw-1.0, 0.4, [[R(m, 13.5, TEXT, False, BODY)]])

rect(s, 7.0, y0, cw, ch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 7.35, y0+0.25, cw-0.6, 0.4, [[R("Технологии и артефакты", 16, CYAN, True, HEAD)]])
stack = [
    "scikit-learn · pandas · numpy",
    "обученная модель (pickle) + метрики (JSON)",
    "rollout-предсказания в CSV",
    "общий формат данных для обеих визуализаций",
]
for i, m in enumerate(stack):
    yy = y0+0.85+i*0.5
    oval(s, 7.5, yy+0.12, 0.06, 0.06, fill=CYAN)
    text(s, 7.75, yy, cw-1.0, 0.4, [[R(m, 13.5, TEXT, False, BODY)]])
page_no(s, 6)

# ============================================================ Slide 7 — Accuracy
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Результаты · точность", GREEN)
title_head(s, 0.9, 1.0, 11, "Насколько точна модель")
# big callouts
calls = [("R²  ≈  0.99999", "коэффициент детерминации", GREEN), ("MAE  ≈  1.5×10⁻⁶", "средняя абсолютная ошибка", CYAN)]
for i, (big, lab, col) in enumerate(calls):
    yy = 2.1 + i*1.45
    rect(s, 0.9, yy, 5.2, 1.25, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    rect(s, 0.9, yy, 0.08, 1.25, fill=col)
    text(s, 1.3, yy+0.18, 4.7, 0.6, [[R(big, 27, col, True, HEAD)]])
    text(s, 1.3, yy+0.8, 4.7, 0.35, [[R(lab, 13, MUTED, False, BODY)]])
text(s, 0.9, 5.15, 5.3, 1.6, [[
    R("Лучшая модель — velocity baseline. ", 13.5, TEXT, True, BODY),
    R("На гладких орбитах прогноз почти совпадает с истиной; на сценарии столкновения (002) предсказание закономерно расходится — это видно в визуализации.", 13.5, MUTED),
]])
# manual RMSE bars
bx, by, bw = 6.9, 2.15, 5.4
text(s, bx, by-0.45, bw, 0.4, [[R("RMSE по моделям (меньше — лучше)", 14.5, TEXT, True, HEAD)]])
bars = [("velocity baseline", 2.59e-6, GREEN), ("polynomial-ridge", 3.60e-3, CYAN),
        ("ridge Δ", 3.96e-3, VIOLET), ("mean-Δ", 6.05e-3, PINK)]
mx = max(v for _, v, _ in bars)
full = 3.55
lblw = 1.78
for i, (nm, v, col) in enumerate(bars):
    yy = by + i*0.92
    text(s, bx, yy, lblw, 0.5, [[R(nm, 12, MUTED, False, BODY)]], anchor=MSO_ANCHOR.MIDDLE)
    rect(s, bx+lblw, yy+0.06, full, 0.34, fill=CARD2, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    wv = max(0.06, full * (v/mx))
    rect(s, bx+lblw, yy+0.06, wv, 0.34, fill=col, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    val = "≈0 (2.6e-6)" if v < 1e-4 else f"{v:.1e}".replace("e-0", "e-")
    text(s, bx+lblw+full+0.1, yy, 1.1, 0.46, [[R(val, 11, col, True, HEAD)]], anchor=MSO_ANCHOR.MIDDLE)
page_no(s, 7)

# ============================================================ Slide 8 — Unity viz
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Модуль 3 · Визуализация", VIOLET)
title_head(s, 0.9, 1.0, 8, "Интерактивная 3D-сцена (Unity)")
uf = [
    ("Реальные тела + ML-прогноз вместе", "цветовое различие, линия ошибки между ними"),
    ("Переключатели Real / ML / Paths", "включай и выключай слои на лету"),
    ("Полные траектории и следы", "видно весь путь каждого тела"),
    ("Размер тел по массе", "звезда крупная, луна видна и облетает планету"),
    ("Bloom и постобработка", "свечение тел; авто-загрузка сценариев из CSV"),
]
fy = 2.0
for i, (h, d) in enumerate(uf):
    yy = fy + i*0.92
    oval(s, 1.05, yy+0.16, 0.08, 0.08, fill=VIOLET)
    text(s, 1.35, yy, 6.1, 0.4, [[R(h, 14.5, TEXT, True, BODY)]])
    text(s, 1.35, yy+0.34, 6.1, 0.4, [[R(d, 12, MUTED, False, BODY)]])
img_box(s, IMG_CMP_002, 7.95, 1.95, 4.7, 4.6)
text(s, 7.95, 6.62, 4.7, 0.35, [[R("002 «столкновение»: сплошная — истина, пунктир — прогноз", 11.5, MUTED, False, BODY, True)]], align=PP_ALIGN.CENTER)
page_no(s, 8)

# ============================================================ Slide 9 — Web viz + stack
s = prs.slides.add_slide(BLANK); slide_bg(s)
kicker(s, 0.9, 0.65, "Визуализация · Web и стек")
title_head(s, 0.9, 1.0, 11, "Веб-просмотр и технологии")
# left: web card
rect(s, 0.9, 2.05, 5.5, 4.4, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 1.25, 2.3, 4.9, 0.5, [[R("Браузерная визуализация (React)", 16.5, CYAN, True, HEAD)]])
webf = [
    "лёгкий просмотр предсказаний без Unity",
    "единый источник данных (trajectories.json)",
    "быстрый запуск через локальный сервер",
    "удобно показать результат «в один клик»",
]
for i, m in enumerate(webf):
    yy = 2.95 + i*0.62
    oval(s, 1.4, yy+0.13, 0.06, 0.06, fill=CYAN)
    text(s, 1.66, yy, 4.5, 0.5, [[R(m, 13.5, TEXT, False, BODY)]])
text(s, 1.25, 5.55, 4.9, 0.8, [[R("Две визуализации, один пайплайн: Unity — детальная 3D-сцена, Web — мгновенный обзор.", 12.5, MUTED, False, BODY, True)]])
# right: tech stack grid
techs = [("Go", "симулятор", CYAN), ("Python", "ML / sklearn", GOLD),
         ("Unity 6 · C#", "3D / URP", VIOLET), ("React", "web-визуализация", GREEN)]
gx0, gy0, gcw, gch, ggap = 6.85, 2.05, 2.85, 2.05, 0.3
for i, (t1, t2, col) in enumerate(techs):
    r, c = divmod(i, 2)
    x = gx0 + c*(gcw+ggap); y = gy0 + r*(gch+ggap)
    rect(s, x, y, gcw, gch, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.07)
    oval(s, x+0.55, y+0.62, 0.13, 0.13, fill=col)
    text(s, x+0.32, y+0.95, gcw-0.6, 0.5, [[R(t1, 18, TEXT, True, HEAD)]])
    text(s, x+0.32, y+1.42, gcw-0.6, 0.4, [[R(t2, 12.5, MUTED, False, BODY)]])
page_no(s, 9)

# ============================================================ Slide 10 — Summary
s = prs.slides.add_slide(BLANK); slide_bg(s)
# orbit motif faint bottom-right
oval(s, 12.2, 6.9, 2.4, 1.5, line=DIM, line_w=1.2)
oval(s, 12.2, 6.9, 1.6, 1.0, line=DIM, line_w=1.2)
oval(s, 12.2, 6.9, 0.22, 0.22, fill=GOLD)
kicker(s, 0.9, 0.7, "Итоги")
title_head(s, 0.9, 1.05, 11, "Что готово и что дальше")
# done card
rect(s, 0.9, 2.2, 5.7, 4.0, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 1.25, 2.45, 5.0, 0.5, [[R("✓  Сделано (MVP)", 17, GREEN, True, HEAD)]])
done = [
    "сквозной пайплайн: симуляция → ML → визуализация",
    "честная оценка модели на 6 сценариях",
    "интерактивная 3D-сцена с прогнозом vs истиной",
    "браузерная визуализация результатов",
]
for i, m in enumerate(done):
    yy = 3.1 + i*0.7
    oval(s, 1.4, yy+0.13, 0.06, 0.06, fill=GREEN)
    text(s, 1.66, yy, 4.7, 0.6, [[R(m, 13.5, TEXT, False, BODY)]])

rect(s, 6.95, 2.2, 5.7, 4.0, fill=CARD, line=LINE, line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
text(s, 7.3, 2.45, 5.0, 0.5, [[R("→  Дальнейшие шаги", 17, CYAN, True, HEAD)]])
nxt = [
    "дедупликация датасетов в репозитории",
    "больше моделей и сценариев",
    "тесная связка Unity ↔ Web",
    "оценка ML на длинном rollout-горизонте",
]
for i, m in enumerate(nxt):
    yy = 3.1 + i*0.7
    oval(s, 7.45, yy+0.13, 0.06, 0.06, fill=CYAN)
    text(s, 7.71, yy, 4.7, 0.6, [[R(m, 13.5, TEXT, False, BODY)]])
text(s, 0.9, 6.55, 11, 0.5, [[R("Спасибо за внимание!", 16, MUTED, True, HEAD, True)]])
page_no(s, 10)

prs.save(OUT)
print("saved:", OUT)
print("slides:", len(prs.slides._sldIdLst))
