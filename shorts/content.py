"""오늘의 콘텐츠(JSON) 준비.

content/queue/ 의 {kind}_NNN.json 을 이름순으로 하나씩 소비한다.
큐 파일은 Claude에게 만들어 달라고 해서 넣는다 → API 키 불필요.
"""
import json
import shutil
from datetime import date

from . import config

KINDS = ("hangul", "words")


def load_history():
    if config.HISTORY_FILE.exists():
        return json.loads(config.HISTORY_FILE.read_text(encoding="utf-8"))
    return {"hangul_day": 0, "words_day": 0, "words": [], "rendered": []}


def save_history(h):
    config.HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.HISTORY_FILE.write_text(json.dumps(h, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def queue_files(kind):
    return sorted(config.QUEUE_DIR.glob(f"{kind}_*.json"))


def _need(obj, keys, where):
    for k in keys:
        assert obj.get(k), f"{where}에 '{k}' 없음: {obj}"


def validate(kind, data):
    if kind == "hangul":
        _need(data, ("title", "letters"), "hangul")
        for l in data["letters"]:
            _need(l, ("letter", "roman", "say", "tip", "word", "word_roman", "meaning"), "letters 항목")
        for q in data.get("quiz", []):
            _need(q, ("text", "roman"), "quiz 항목")
    elif kind == "words":
        _need(data, ("words",), "words")
        for w in data["words"]:
            _need(w, ("word", "roman", "meaning"), "words 항목")
            if w.get("example"):
                _need(w, ("example_en",), "예문 영어 번역")
    else:
        raise AssertionError(f"알 수 없는 종류: {kind}")


def check_queue(kind):
    """큐 전체 검증: 형식 오류 + (단어 시리즈) 이미 쓴/큐 안에서 겹치는 단어. 문제 목록 반환."""
    h = load_history()
    seen = {w: "history" for w in h.get("words", [])}
    problems = []
    for f in queue_files(kind):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            validate(kind, data)
        except Exception as e:
            problems.append(f"{f.name}: {e}")
            continue
        if kind == "words":
            for w in data["words"]:
                if w["word"] in seen:
                    problems.append(f"{f.name}: '{w['word']}' 중복 (이미 {seen[w['word']]})")
                seen.setdefault(w["word"], f.name)
    return problems


def get_content(kind):
    """(data, queue_file) 반환. data에는 day 번호가 채워진다."""
    files = queue_files(kind)
    if not files:
        raise SystemExit(f"큐가 비었습니다: {config.QUEUE_DIR}/{kind}_*.json 를 추가하세요 (Claude에게 요청)")
    data = json.loads(files[0].read_text(encoding="utf-8"))
    validate(kind, data)
    data["type"] = kind
    data["day"] = load_history().get(f"{kind}_day", 0) + 1
    data.setdefault("date", date.today().isoformat())
    return data, files[0]


def commit(kind, data, qfile, tts="edge"):
    """렌더 성공 후 히스토리 기록 + 큐 파일을 used/로 이동."""
    h = load_history()
    h[f"{kind}_day"] = max(h.get(f"{kind}_day", 0), data["day"])
    if kind == "words":
        h.setdefault("words", []).extend(w["word"] for w in data["words"])
    h.setdefault("rendered", []).append({"date": data["date"], "type": kind, "day": data["day"],
                                        "file": qfile.name, "tts": tts})
    save_history(h)
    config.USED_DIR.mkdir(parents=True, exist_ok=True)
    shutil.move(str(qfile), config.USED_DIR / qfile.name)
