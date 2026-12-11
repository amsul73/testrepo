"""채널 브랜딩 이미지 생성: 프로필(800x800), 유튜브 배너(2560x1440).
python branding/make_branding.py  →  branding/profile.png, branding/banner.png"""
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
RED, NAVY, CREAM, WHITE = (226, 62, 87), (0, 71, 160), (244, 240, 230), (255, 255, 255)
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc"


def font(size, bold=True):
    return ImageFont.truetype(FONT.format("Bold" if bold else "Regular"), size)


def bubble(d, cx, cy, w, h, color):
    """둥근 말풍선 (꼬리는 왼쪽 아래)."""
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d.rounded_rectangle((x0, y0, x1, y1), radius=h * 0.32, fill=color)
    d.polygon([(x0 + w * 0.18, y1 - 2), (x0 + w * 0.10, y1 + h * 0.22), (x0 + w * 0.36, y1 - 2)], fill=color)


def centered(d, text, cx, cy, f, fill):
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text((cx - (r - l) / 2 - l, cy - (b - t) / 2 - t), text, font=f, fill=fill)


def logo(d, cx, cy, s):
    """말풍선 + '친'. s = 말풍선 높이."""
    bubble(d, cx, cy - s * 0.06, s * 1.18, s, RED)
    centered(d, "친", cx, cy - s * 0.08, font(int(s * 0.66)), WHITE)


def profile():
    img = Image.new("RGB", (800, 800), CREAM)
    d = ImageDraw.Draw(img)
    logo(d, 400, 390, 400)
    img.save(OUT / "profile.png")


def banner():
    W, H = 2560, 1440
    img = Image.new("RGB", (W, H), CREAM)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    rnd = random.Random(7)
    jamo = "ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎㅏㅓㅗㅜㅡㅣ한글친구"
    safe = (W / 2 - 800, H / 2 - 240, W / 2 + 800, H / 2 + 240)   # 가운데 1546x423 + 여유: 장식 없음
    # 겹치지 않게 격자 + 약간의 흔들림으로 배치
    for gx in range(0, W, 230):
        for gy in range(0, H, 230):
            x, y = gx + rnd.randint(10, 60), gy + rnd.randint(10, 60)
            if safe[0] - 200 < x < safe[2] + 20 and safe[1] - 200 < y < safe[3] + 20:
                continue
            if rnd.random() < 0.35:
                continue
            ch = rnd.choice(jamo)
            col = rnd.choice([RED, NAVY])
            ld.text((x, y), ch, font=font(rnd.randint(110, 150)), fill=col + (rnd.randint(30, 50),))
    img.paste(layer, (0, 0), layer)
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, H / 2
    # 가운데: [로고] Chingu Korean / 한 줄 소개 / 배지
    title_f = font(140)
    t1, t2 = "Chingu ", "Korean"
    w1, w2 = d.textlength(t1, font=title_f), d.textlength(t2, font=title_f)
    logo_s = 160
    total = logo_s * 1.18 + 50 + w1 + w2
    x = cx - total / 2
    logo(d, x + logo_s * 0.59, cy - 95, logo_s)
    tx = x + logo_s * 1.18 + 50
    l, t, r, b = d.textbbox((0, 0), "Ch", font=title_f)
    ty = cy - 95 - (b - t) / 2 - t
    d.text((tx, ty), t1, font=title_f, fill=RED)
    d.text((tx + w1, ty), t2, font=title_f, fill=NAVY)
    centered(d, "Learn Korean in 60 seconds a day", cx, cy + 55, font(64, False), NAVY)
    pill_f = font(40)
    pt = "New Shorts every day  ·  Hangul → Words → K-drama phrases"
    pw = d.textlength(pt, font=pill_f) + 80
    d.rounded_rectangle((cx - pw / 2, cy + 120, cx + pw / 2, cy + 200), 40, fill=RED)
    centered(d, pt, cx, cy + 158, pill_f, WHITE)
    img.save(OUT / "banner.png", optimize=True)


if __name__ == "__main__":
    profile()
    banner()
    print("saved:", OUT / "profile.png", OUT / "banner.png")
