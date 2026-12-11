"""업로드용 제목/설명/태그 텍스트 (YouTube + Instagram/TikTok 캡션)."""
from . import config as C

BASE_TAGS = ["learnkorean", "korean", "koreanlanguage", "studykorean", "koreanforbeginners"]


def metadata(data):
    if data["type"] == "hangul":
        letters = " ".join(l["letter"] for l in data["letters"])
        title = f"Learn Korean Alphabet Day {data['day']}: {data['title']} {letters} #shorts"
        lines = [f"{l['letter']} [{l['roman']}] — {l['word']} ({l['word_roman']}) = {l['meaning']}"
                 for l in data["letters"]]
        hook = f"Hangul Day {data['day']}: {data['title']} 🇰🇷 Can you read them all?"
        tags = BASE_TAGS + ["hangul", "koreanalphabet", "learnhangul"]
    else:
        theme = f" ({data['theme']})" if data.get("theme") else ""
        n = len(data["words"])
        title = f"{n} Korean Words for Beginners Day {data['day']}{theme} #shorts"
        lines = [f"{w['word']} ({w['roman']}) — {w['meaning']}" for w in data["words"]]
        hook = f"{n} Korean words for beginners{theme} 🇰🇷 How many did you know?"
        tags = BASE_TAGS + ["koreanwords", "koreanvocabulary", "kdrama"]
    hashtags = " ".join(f"#{t}" for t in tags[:5])
    desc = (hook + "\n\n" + "\n".join(lines)
            + f"\n\nNew lesson every day on {C.CHANNEL_NAME} — subscribe and learn Korean with your Korean chingu (friend)!"
            + "\nComment your score below 👇\n\n" + hashtags + " #shorts")
    caption = (hook + "\n\n" + "\n".join(lines) + "\n\nFollow for a new Korean lesson every day!\n\n"
               + " ".join(f"#{t}" for t in tags) + " #fyp")
    return title[:100], desc[:4900], tags, caption[:2100]


def write_upload_info(data, path):
    title, desc, tags, caption = metadata(data)
    text = (f"[TITLE]\n{title}\n\n[YOUTUBE DESCRIPTION]\n{desc}\n\n[YOUTUBE TAGS]\n{', '.join(tags)}\n\n"
            f"[INSTAGRAM / TIKTOK CAPTION]\n{caption}\n")
    path.write_text(text, encoding="utf-8")
    return text
