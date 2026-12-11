"""채널/영상 공통 설정. 대부분 환경변수로 덮어쓸 수 있다."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
QUEUE_DIR = ROOT / "content" / "queue"      # Claude가 만든 JSON을 여기에 넣으면 이름순으로 사용
USED_DIR = ROOT / "content" / "used"        # 사용한 큐 파일은 여기로 이동
HISTORY_FILE = ROOT / "data" / "history.json"

# 영상 규격 (Shorts / Reels / TikTok 공통 9:16)
WIDTH, HEIGHT = 1080, 1920
FPS = 30

# 색상
BG = (255, 255, 255)
TEXT = (25, 25, 25)
SUB = (110, 110, 110)
ACCENT = (226, 62, 87)      # 한국 느낌의 빨강
BLUE = (0, 71, 160)         # 태극 파랑
CARD = (246, 246, 246)
INK = (40, 46, 58)

# 폰트 (Noto Sans CJK: 한글 + 영문. apt install fonts-noto-cjk)
FONT_CANDIDATES = [
    os.getenv("FONT_PATH", ""),
    "/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-{w}.ttc",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "C:/Windows/Fonts/malgun.ttf",
]

# TTS (edge-tts, 무료·API 키 불필요). 실패하면 gTTS로 대체
#   한국어 여성: ko-KR-SunHiNeural(기본), ko-KR-JiMinNeural, ko-KR-SeoHyeonNeural, ko-KR-YuJinNeural
#   영어 여성:   en-US-JennyNeural(기본), en-US-AvaNeural, en-US-AriaNeural, en-US-EmmaNeural
TTS_ENABLED = os.getenv("TTS_ENABLED", "1") == "1"
VOICE_KO = os.getenv("VOICE_KO", "ko-KR-SunHiNeural")
VOICE_EN = os.getenv("VOICE_EN", "en-US-JennyNeural")
TTS_RATE_KO = os.getenv("TTS_RATE_KO", "-10%")   # 학습자용으로 한국어는 조금 천천히
TTS_RATE_EN = os.getenv("TTS_RATE_EN", "+0%")
READ_MEANING = os.getenv("READ_MEANING", "1") == "1"   # 정답 화면에서 영어 뜻도 읽기
MEANING_GAP = float(os.getenv("MEANING_GAP", "0.8"))   # 한국어 발음 → 영어 뜻 사이 간격(초)
QUEUE_WARN_DAYS = 3   # 큐 남은 일수가 이 이하면 경고

# 채널 표기
CHANNEL_NAME = os.getenv("CHANNEL_NAME", "Chingu Korean")
CTA_TEXT = os.getenv("CTA_TEXT", "Follow for a new Korean lesson every day!")
