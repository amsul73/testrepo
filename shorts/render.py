"""Pillow로 장면(PNG) 그리기.
콘텐츠는 Shorts/Reels/TikTok UI(위 상태바, 아래 캡션·버튼)에 가리지 않도록 y=220~1500 안에 배치."""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from . import config as C

SAFE_TOP, SAFE_BOTTOM = 220, 1500
MARGIN = 90
WHITE = (255, 255, 255)
INK = C.INK


@lru_cache(maxsize=64)
def font(size, bold=False):
    w = "Bold" if bold else "Regular"
    for cand in C.FONT_CANDIDATES:
        if not cand:
            continue
        try:
            return ImageFont.truetype(cand.format(w=w), size)
        except OSError:
            continue
    raise SystemExit("한글 폰트를 찾을 수 없습니다. fonts-noto-cjk 설치 또는 FONT_PATH 지정 필요")


def canvas(bg=C.BG):
    img = Image.new("RGB", (C.WIDTH, C.HEIGHT), bg)
    return img, ImageDraw.Draw(img)


def text_w(d, text, f):
    return d.textlength(text, font=f)


def wrap(d, text, f, max_w):
    """단어(띄어쓰기) 단위 줄바꿈. 한 단어가 너무 길면 글자 단위."""
    lines, cur = [], ""
    for u in text.split(" "):
        trial = f"{cur} {u}" if cur else u
        if text_w(d, trial, f) <= max_w:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = u
        while text_w(d, cur, f) > max_w and len(cur) > 1:   # 아주 긴 단어
            k = len(cur)
            while k > 1 and text_w(d, cur[:k], f) > max_w:
                k -= 1
            lines.append(cur[:k])
            cur = cur[k:]
    if cur:
        lines.append(cur)
    return lines


def center(d, text, y, f, fill=C.TEXT, max_w=None, spacing=1.25):
    """가운데 정렬로 쓰고 다음 y 반환."""
    max_w = max_w or C.WIDTH - MARGIN * 2
    for line in wrap(d, text, f, max_w):
        d.text(((C.WIDTH - text_w(d, line, f)) / 2, y), line, font=f, fill=fill)
        y += int(f.size * spacing)
    return y


def fit_font(d, text, max_w, start, bold=True, min_size=50):
    size = start
    while size > min_size and text_w(d, text, font(size, bold)) > max_w:
        size -= 6
    return font(size, bold)


def header(d, label, sub=None, color=C.ACCENT):
    d.text((MARGIN, SAFE_TOP - 90), label, font=font(44, True), fill=color)
    if sub:
        f = font(40)
        d.text((C.WIDTH - MARGIN - text_w(d, sub, f), SAFE_TOP - 86), sub, font=f, fill=C.SUB)
    d.line((MARGIN, SAFE_TOP - 20, C.WIDTH - MARGIN, SAFE_TOP - 20), fill=(225, 225, 225), width=3)


def progress(d, i, n, y=SAFE_BOTTOM + 10, color=C.ACCENT):
    gap, r = 26, 9
    x0 = (C.WIDTH - (n - 1) * (gap + r * 2)) / 2
    for k in range(n):
        x = x0 + k * (gap + r * 2)
        fill = color if k < i else (C.TEXT if k == i else (215, 215, 215))
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def badge(d, text, y, bg, fg=WHITE, size=60):
    f = font(size, True)
    w = text_w(d, text, f)
    h = int(size * 1.75)
    d.rounded_rectangle(((C.WIDTH - w) / 2 - 40, y, (C.WIDTH + w) / 2 + 40, y + h), h // 2, fill=bg)
    d.text(((C.WIDTH - w) / 2, y + (h - size) / 2 - size * 0.18), text, font=f, fill=fg)
    return y + h


def card(d, top, height, bg_shadow, fill=WHITE, radius=50):
    d.rounded_rectangle((MARGIN, top + 10, C.WIDTH - MARGIN, top + height + 10), radius, fill=bg_shadow)
    d.rounded_rectangle((MARGIN, top, C.WIDTH - MARGIN, top + height), radius, fill=fill)


def shade(rgb, k=14):
    return tuple(max(c - k, 0) for c in rgb)


def countdown(d, y, count, color=C.ACCENT):
    cx, cy, r = C.WIDTH // 2, y + 110, 110
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=12)
    f = font(130, True)
    s = str(count)
    d.text((cx - text_w(d, s, f) / 2, cy - f.size * 0.66), s, font=f, fill=color)


def cta_banner(d, y=SAFE_BOTTOM - 10, text=None, color=C.ACCENT):
    """화면 하단 팔로우 유도 배너."""
    text = text or C.CTA_TEXT
    f = fit_font(d, text, C.WIDTH - MARGIN * 2 - 80, 42, min_size=30)
    w = text_w(d, text, f)
    pad_x, h = 40, 86
    x0 = (C.WIDTH - w) / 2 - pad_x
    d.rounded_rectangle((x0, y, x0 + w + pad_x * 2, y + h), h // 2, fill=color)
    d.text(((C.WIDTH - w) / 2, y + (h - f.size) / 2 - f.size * 0.15), text, font=f, fill=WHITE)


# ================= 한글 시리즈 (hangul): 자모 → 소리 → 예시 단어 → 읽기 퀴즈 =================
# 크림 배경 + 파랑 포인트 (단어 시리즈와 구분되는 고정 색 = 채널 그리드에서 시리즈로 보임)
HG_BG, HG_POINT, HG_BADGE = (244, 240, 230), C.BLUE, C.ACCENT


def hg_label(data):
    return f"Hangul Day {data['day']}"


def hangul_intro(data):
    """썸네일 겸 인트로: 'Learn Hangul' + 오늘 배울 글자 카드 + 주제."""
    img, d = canvas(HG_BG)
    badge(d, hg_label(data), 300, HG_BADGE)
    y = center(d, "Learn Korean", 470, font(120, True), INK)
    y = center(d, "Alphabet", y - 10, font(150, True), HG_POINT)
    top = y + 40
    card(d, top, 470, shade(HG_BG))
    letters = "  ".join(l["letter"] for l in data["letters"])
    lf = fit_font(d, letters, C.WIDTH - MARGIN * 2 - 80, 230, min_size=120)
    center(d, letters, top + 40 + (230 - lf.size) // 2, lf, INK)
    center(d, data["title"], top + 330, fit_font(d, data["title"], C.WIDTH - MARGIN * 2 - 80, 72, min_size=48),
           HG_POINT)
    center(d, "Can you read Korean in 60 seconds?", top + 530, font(52, True), INK)
    return img


def hangul_letter(data, i):
    """글자 하나: 큰 자모 + 로마자 + 소리 팁 + 조합 예시(ㄱ + ㅏ = 가)."""
    l = data["letters"][i]
    img, d = canvas()
    header(d, hg_label(data), f"{i + 1} / {len(data['letters'])}", HG_POINT)
    top = SAFE_TOP + 60
    d.rounded_rectangle((MARGIN + 120, top, C.WIDTH - MARGIN - 120, top + 460), 50, fill=HG_BG)
    center(d, l["letter"], top + 40, font(340, True), INK)
    y = center(d, f"[ {l['roman']} ]", top + 500, font(96, True), C.ACCENT)
    y = center(d, l["tip"], y + 20, font(56), C.TEXT, max_w=C.WIDTH - MARGIN * 2)
    if l.get("combo"):
        box = y + 50
        d.rounded_rectangle((MARGIN, box, C.WIDTH - MARGIN, box + 190), 30, fill=C.CARD)
        center(d, l["combo"], box + 40, fit_font(d, l["combo"], C.WIDTH - MARGIN * 2 - 60, 96, min_size=60), INK)
    progress(d, i, len(data["letters"]), color=HG_POINT)
    return img


def hangul_word(data, i):
    """그 글자가 들어간 예시 단어."""
    l = data["letters"][i]
    img, d = canvas()
    header(d, hg_label(data), f"{i + 1} / {len(data['letters'])}", HG_POINT)
    badge(d, f"{l['letter']}  [{l['roman']}]", SAFE_TOP + 60, HG_POINT, size=56)
    center(d, "Example word", SAFE_TOP + 230, font(48, True), C.SUB)
    y = center(d, l["word"], SAFE_TOP + 330, fit_font(d, l["word"], C.WIDTH - MARGIN * 2, 230), INK)
    y = center(d, l["word_roman"], y + 10, font(80), C.ACCENT)
    center(d, l["meaning"], y + 40, font(92, True), C.TEXT)
    progress(d, i + 1, len(data["letters"]), color=HG_POINT)
    return img


def hangul_quiz(data, j, count, reveal=False):
    """읽기 퀴즈: 오늘 배운 글자로 된 글자/단어를 읽어보기."""
    q = data["quiz"][j]
    img, d = canvas()
    header(d, f"{hg_label(data)} · Quiz", f"{j + 1} / {len(data['quiz'])}", HG_POINT)
    center(d, "Can you read it?", SAFE_TOP + 120, font(68, True), C.SUB)
    y = center(d, q["text"], SAFE_TOP + 300, fit_font(d, q["text"], C.WIDTH - MARGIN * 2, 260), INK)
    if reveal:
        y = center(d, q["roman"], y + 30, font(110, True), C.ACCENT)
        if q.get("meaning"):
            center(d, q["meaning"], y + 20, font(72), C.SUB)
    else:
        countdown(d, y + 60, count, HG_POINT)
    return img


def hangul_review(data, cta=True):
    """마지막 복습표: 오늘 글자 + 로마자 + 예시 단어. 캡처 유도."""
    img, d = canvas()
    header(d, f"{hg_label(data)} · Review", "Screenshot this!", HG_POINT)
    n = len(data["letters"])
    row_h = min(230, (SAFE_BOTTOM - SAFE_TOP - 140) // max(n, 1))
    y = SAFE_TOP + 30
    lf, rf, wf = font(int(row_h * 0.62), True), font(int(row_h * 0.30), True), font(int(row_h * 0.27))
    for l in data["letters"]:
        d.rounded_rectangle((MARGIN, y, C.WIDTH - MARGIN, y + row_h - 24), 30, fill=HG_BG)
        mid = y + (row_h - 24) / 2
        d.text((MARGIN + 50, mid - lf.size * 0.62), l["letter"], font=lf, fill=INK)
        d.text((MARGIN + 50 + row_h * 0.85, mid - rf.size * 0.62), f"[{l['roman']}]", font=rf, fill=C.ACCENT)
        ex = f"{l['word']} · {l['meaning']}"
        while text_w(d, ex, wf) > 470 and len(ex) > 1:
            ex = ex[:-2] + "…"
        d.text((C.WIDTH - MARGIN - 40 - text_w(d, ex, wf), mid - wf.size * 0.62), ex, font=wf, fill=C.TEXT)
        y += row_h
    if cta:
        cta_banner(d, y=SAFE_BOTTOM - 20, color=HG_POINT)
    return img


# ================= 단어 시리즈 (words): 왕초보 단어 10개 퀴즈 =================
# 연한 핑크 배경 + 빨강 포인트
WD_BG, WD_POINT, WD_BADGE = (250, 232, 234), C.ACCENT, C.BLUE


def wd_label(data):
    return f"Korean Words Day {data['day']}"


def hook_word(data):
    return data.get("hook") or max((w["word"] for w in data["words"]), key=len)


def words_intro(data):
    img, d = canvas(WD_BG)
    badge(d, f"Day {data['day']}", 300, WD_BADGE)
    y = center(d, "Korean for", 470, font(120, True), INK)
    y = center(d, "Beginners", y - 10, font(150, True), WD_POINT)
    top = y + 40
    card(d, top, 470, shade(WD_BG))
    hw = hook_word(data)
    hf = fit_font(d, hw, C.WIDTH - MARGIN * 2 - 80, 210)
    center(d, hw, top + 50 + (210 - hf.size) // 2, hf, INK)
    center(d, "Do you know this word?", top + 340, font(64, True), WD_POINT)
    if data.get("theme"):
        center(d, f"#{data['theme']}", top + 530, font(60, True), WD_POINT)
    return img


def _word_top(d, w):
    y = 560
    wf = fit_font(d, w["word"], C.WIDTH - MARGIN * 2, 230)
    y = center(d, w["word"], y, wf, INK)
    return center(d, w["roman"], y + 5, font(76), C.ACCENT)


def words_quiz(data, i, count):
    w = data["words"][i]
    img, d = canvas()
    header(d, wd_label(data), f"{i + 1} / {len(data['words'])}")
    y = _word_top(d, w)
    center(d, "Meaning?", y + 40, font(68, True), C.SUB)
    countdown(d, y + 160, count)
    progress(d, i, len(data["words"]))
    return img


def words_reveal(data, i):
    w = data["words"][i]
    img, d = canvas()
    header(d, wd_label(data), f"{i + 1} / {len(data['words'])}")
    y = _word_top(d, w)
    y = center(d, w["meaning"], y + 30, fit_font(d, w["meaning"], C.WIDTH - MARGIN * 2, 92, min_size=60))
    if w.get("example"):
        box = y + 60
        d.rounded_rectangle((MARGIN - 20, box, C.WIDTH - MARGIN + 20, box + 300), 30, fill=C.CARD)
        mw = C.WIDTH - MARGIN * 2 - 40
        yy = center(d, w["example"], box + 45, fit_font(d, w["example"], mw, 60, min_size=44), INK, max_w=mw)
        if w.get("example_roman"):
            yy = center(d, w["example_roman"], yy, font(38), C.ACCENT, max_w=mw)
        center(d, w.get("example_en", ""), yy + 6, font(42), C.SUB, max_w=mw)
    progress(d, i + 1, len(data["words"]))
    return img


def words_review(data, cta=True):
    img, d = canvas()
    header(d, f"Day {data['day']} · Review", "Screenshot this!")
    words = data["words"]
    row_h = min(120, (SAFE_BOTTOM - SAFE_TOP - 120) // max(len(words), 1))
    y = SAFE_TOP + 20
    fw, fr, fm = font(int(row_h * 0.44), True), font(int(row_h * 0.28)), font(int(row_h * 0.34))
    for k, w in enumerate(words, 1):
        d.text((MARGIN, y + 4), f"{k:>2}", font=fr, fill=C.ACCENT)
        d.text((MARGIN + 70, y - 6), w["word"], font=fw, fill=C.TEXT)
        d.text((MARGIN + 70, y + fw.size + 4), w["roman"], font=fr, fill=C.SUB)
        m = w["meaning"]
        while text_w(d, m, fm) > 440 and len(m) > 1:
            m = m[:-2] + "…"
        d.text((C.WIDTH - MARGIN - text_w(d, m, fm), y + 8), m, font=fm, fill=C.TEXT)
        y += row_h
    if cta:
        cta_banner(d, y=SAFE_BOTTOM - 20)
    return img
