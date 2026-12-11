# Chingu Korean — 외국인을 위한 한국어 쇼츠 파이프라인

영어권 학습자에게 **한국어를 영어로 설명**하는 9:16 쇼츠(YouTube Shorts / Instagram Reels / TikTok 공용)를 자동으로 만듭니다.
API 키는 필요 없습니다. 콘텐츠는 Claude가 큐에 넣고, 음성은 무료 edge-tts(한국어 + 영어 여성 음성)를 씁니다.

```
content/queue/*.json ─▶ Pillow 장면 ─▶ 음성(한국어 발음 + 영어 설명) ─▶ ffmpeg mp4
                                                                      │
매일 GitHub Actions (04~11시 KST 중 성공할 때까지) ────────────────────┴─▶ Releases (mp4 + 썸네일 + 업로드 문구 txt)
                                                                      └─▶ data/history.json (Day 번호, 중복 방지)
```

## 커리큘럼: 기초부터 순서대로 (하루 1개)
`python -m shorts next`가 **한글 시리즈를 먼저 끝내고, 그다음 단어 시리즈**로 넘어갑니다.

| 순서 | 시리즈 | 내용 | 큐 |
|---|---|---|---|
| 1 | **Hangul (한글)** Day 1–12 | 기본 모음 → Y모음 → 자음 → 거센소리 → 된소리 → 이중모음 → 받침 | `hangul_001~012` |
| 2 | **Korean Words** Day 1–7 | 인사 · 가족 · 음식 · 장소 · 기본 동사 · K-드라마 표현 · 감정 | `words_001~007` |

### 영상 구성
- **Hangul (약 40–60초):** 인트로 → (글자 + 로마자 + 소리 팁 + 조합 `ㄱ + ㅏ = 가` → 예시 단어) × 4 → 읽기 퀴즈 3개(3·2·1) → 복습표 + 팔로우 배너
- **Words (약 45–60초):** 인트로 → (단어 + 로마자 → 3·2·1 "Meaning?" → 뜻 + 예문) × 10 → 복습표 + 팔로우 배너

## 업로드 흐름
1. 매일 아침 Actions가 영상을 만들어 Release `hangul_dayNNN` / `words_dayNNN`에 올림
2. Claude가 사용자 PC(Claude 데스크톱 앱 + 화면 제어)에서 Release를 받고 YouTube · Instagram · TikTok에 업로드
3. 업로드 문구는 Release 안 `*.txt`: `[TITLE]`, `[YOUTUBE DESCRIPTION]`, `[YOUTUBE TAGS]`, `[INSTAGRAM / TIKTOK CAPTION]`
4. 썸네일: `*_thumb.jpg` (= 영상 첫 화면)

PC로 한꺼번에 받기: `download/download_windows.bat` (Windows) 또는 `download/download_mac.command` (Mac) 더블클릭
→ `동영상\korean-shorts\` / `~/Movies/korean-shorts/` 에 Day별 폴더로 저장 (GitHub CLI `gh` 필요).

## 샘플 확인
`shorts/` 코드나 `content/samples/`가 바뀌어 push되면 **sample-render** 워크플로가 샘플 2개와 음성 샘플을
`*_sample` prerelease로 올립니다 (매일 기록에는 영향 없음).

## 큐 채우기
Claude에게: *"단어 쇼츠 큐에 다음 7일치 넣어줘. 주제별 10개, 기존 단어 중복 없이."*
형식은 `content/samples/*.json` 참고, 작성 규칙은 [CONTENT_RULES.md](CONTENT_RULES.md).
넣은 뒤 `python -m shorts check` 로 형식/중복 검사. 큐가 3일치 이하로 남으면 Actions 로그에 경고.

## 로컬 실행
```bash
sudo apt install ffmpeg fonts-noto-cjk      # mac: brew install ffmpeg
pip install -r requirements.txt
python -m shorts hangul --file content/samples/hangul_sample.json   # 테스트 (기록 안 남김)
python -m shorts next                # 순서대로 1개 → output/
python -m shorts voices              # 음성 샘플
```

## 설정 (Settings → Secrets and variables → Actions → Variables, 모두 선택)
| 이름 | 기본값 | 설명 |
|---|---|---|
| `CHANNEL_NAME` | `Chingu Korean` | 설명란 표기 |
| `VOICE_KO` | `ko-KR-SunHiNeural` | 한국어 음성. 다른 여성: `ko-KR-JiMinNeural`, `ko-KR-SeoHyeonNeural`, `ko-KR-YuJinNeural` |
| `VOICE_EN` | `en-US-JennyNeural` | 영어 음성. 다른 여성: `en-US-AvaNeural`, `en-US-AriaNeural`, `en-US-EmmaNeural` |

색·속도·간격: `shorts/config.py` / 장면 구성: `shorts/video.py` / 디자인: `shorts/render.py` / 업로드 문구: `shorts/meta.py`
