"""사용법:
  python -m shorts hangul                  # 한글 큐에서 하나 꺼내 렌더 → output/
  python -m shorts words --count 7         # 단어 큐에서 7일치 렌더
  python -m shorts next                    # 순서대로 다음 영상 1개 (한글 큐 → 다 쓰면 단어 큐)
  python -m shorts check                   # 큐 검증 (형식/중복 단어)
  python -m shorts voices                  # 한국어/영어 음성 샘플 mp3
  python -m shorts hangul --file content/samples/hangul_sample.json   # 테스트 렌더 (기록 안 함)
"""
import argparse
import json
import sys
from pathlib import Path

from . import config, content
from .meta import write_upload_info
from .video import render_video


def render_one(kind, data):
    out = config.OUTPUT_DIR / f"{kind}_day{data['day']:03d}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_upload_info(data, out.with_suffix(".txt"))
    render_video(data, out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=[*content.KINDS, "next", "check", "voices"])
    ap.add_argument("--file", help="이 JSON으로 테스트 렌더 (히스토리 기록 안 함)")
    ap.add_argument("--count", type=int, default=1, help="큐에서 몇 개 렌더할지")
    ap.add_argument("--day", type=int, help="--file과 함께: Day 번호 지정 (재생성용)")
    a = ap.parse_args()

    if a.kind == "voices":
        from .video import KO, EN, tts
        config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        for name, text, lang in [("ko", "아. 가. 안녕하세요. 감사합니다.", KO),
                                 ("en", "Learn the Korean alphabet. Day one: basic vowels.", EN)]:
            tts(text, lang, config.OUTPUT_DIR / f"voice_{name}.mp3")
            print(f"  {lang} → output/voice_{name}.mp3")
        return

    if a.kind == "check":
        problems = sum((content.check_queue(k) for k in content.KINDS), [])
        for p in problems:
            print("  ✗", p)
        print("큐: " + ", ".join(f"{k} {len(content.queue_files(k))}일치" for k in content.KINDS))
        sys.exit(1 if problems else 0)

    if a.file:
        data = json.loads(Path(a.file).read_text(encoding="utf-8"))
        content.validate(a.kind, data)
        data.update(type=a.kind, date="sample", day=a.day or data.get("day", 1))
        render_one(a.kind, data)
        return

    if a.kind == "next":   # 기초부터 차례대로: 한글을 다 배우면 단어 시리즈로 넘어감
        a.kind = next((k for k in content.KINDS if content.queue_files(k)), content.KINDS[-1])

    for _ in range(a.count):
        if not content.queue_files(a.kind):
            break
        data, qfile = content.get_content(a.kind)
        render_one(a.kind, data)
        from .video import _engine
        content.commit(a.kind, data, qfile, _engine["name"])
    left = len(content.queue_files(a.kind))
    print(f"{a.kind} 큐 남은 일수: {left}")
    if left <= config.QUEUE_WARN_DAYS:
        print(f"::warning::{a.kind} 큐가 {left}일치 남았습니다. Claude에게 다음 배치를 요청하세요.")


if __name__ == "__main__":
    main()
