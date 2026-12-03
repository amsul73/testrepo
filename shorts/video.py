"""장면 목록 → TTS 음성 → ffmpeg로 mp4 합성."""
import asyncio
import math
import os
import shutil
import subprocess
import time
from pathlib import Path

from . import config as C
from . import render as R

KO, EN = "ko", "en"


class Scene:
    def __init__(self, image, duration, tts=None, pad=0.6, lead=0.0):
        self.image = image          # PIL.Image
        self.duration = duration    # 최소 길이(초)
        self.tts = tts              # [(text, KO|EN[, 뒤 간격초]), ...] 순서대로 읽음 (간격 기본 0.25초)
        self.pad = pad              # 음성 뒤 여유
        self.lead = lead            # 화면이 뜬 뒤 음성 시작까지 대기(초)


def _countdown(img_fn, n_scenes=(3, 2, 1)):
    return [Scene(img_fn(n), 0.5) for n in n_scenes]


def hangul_scenes(data):
    title = data.get("title_tts", data["title"])
    s = [Scene(R.hangul_intro(data), 2.5,
               [(f"Learn the Korean alphabet. Day {data['day']}: {title}.", EN)], pad=0.4)]
    for i, l in enumerate(data["letters"]):
        say = [(l["say"], KO, 0.5), (l.get("tip_tts", l["tip"]), EN, 0.5), (l["say"], KO)]
        s.append(Scene(R.hangul_letter(data, i), 3.0, say, pad=0.6, lead=0.3))
        s.append(Scene(R.hangul_word(data, i), 2.2,
                       [(l["word"], KO, C.MEANING_GAP), (l["meaning_tts"] if l.get("meaning_tts") else l["meaning"], EN)],
                       pad=0.6, lead=0.2))
    if data.get("quiz"):
        s.append(Scene(R.hangul_quiz(data, 0, 3), 1.6, [("Now, can you read these?", EN)], pad=0.3))
        for j, q in enumerate(data["quiz"]):
            s += _countdown(lambda n, j=j: R.hangul_quiz(data, j, n))
            s.append(Scene(R.hangul_quiz(data, j, 0, reveal=True), 1.8, [(q.get("say", q["text"]), KO)],
                           pad=0.7, lead=0.2))
    s.append(Scene(R.hangul_review(data), 4.5, [(C.CTA_TEXT, EN)], pad=1.2))
    return s


def words_scenes(data):
    n = len(data["words"])
    s = [Scene(R.words_intro(data), 2.5,
               [(f"{n} Korean words for beginners. How many do you know?", EN)], pad=0.3)]
    for i, w in enumerate(data["words"]):
        s += _countdown(lambda k, i=i: R.words_quiz(data, i, k))
        say = [(w.get("say", w["word"]), KO, C.MEANING_GAP)]
        if C.READ_MEANING:
            say.append((w.get("meaning_tts", w["meaning"]), EN))
        s.append(Scene(R.words_reveal(data, i), 2.4, say, pad=0.6, lead=0.3))
    s.append(Scene(R.words_review(data), 4.5, [(C.CTA_TEXT, EN)], pad=1.2))
    return s


def build_scenes(data):
    return hangul_scenes(data) if data["type"] == "hangul" else words_scenes(data)


def _ffprobe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    return float(out.stdout.strip() or 0)


async def _edge_tts(text, voice, rate, path):
    import edge_tts
    proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy") or None
    await edge_tts.Communicate(text, voice, rate=rate, proxy=proxy).save(str(path))


_engine = {"name": "edge"}


def tts(text, lang, path):
    """edge-tts(고품질) → 계속 실패하면 이 영상은 끝까지 gTTS로 대체 (음성이 섞이지 않게)."""
    voice, rate = (C.VOICE_KO, C.TTS_RATE_KO) if lang == KO else (C.VOICE_EN, C.TTS_RATE_EN)
    if _engine["name"] == "edge":
        err = None
        for t in range(3):
            try:
                asyncio.run(_edge_tts(text, voice, rate, path))
                return
            except Exception as e:
                err = e
                time.sleep(2 * (t + 1))
        if os.getenv("TTS_STRICT") == "1":   # 재생성 모드: 대체 음성 금지
            raise RuntimeError(f"edge-tts 실패: {err}")
        print(f"::warning::edge-tts 실패({type(err).__name__}) → 이 영상은 gTTS 음성으로 대체합니다")
        _engine["name"] = "gtts"
    from gtts import gTTS
    gTTS(text, lang=lang, slow=False).save(str(path))


def make_audio(scene, idx, work):
    """여러 문장을 하나의 오디오로 이어 붙여 경로 반환. TTS 실패 시 None(무음)."""
    if not (scene.tts and C.TTS_ENABLED):
        return None
    parts = []
    try:
        for k, (text, lang, *gap) in enumerate(scene.tts):
            p = work / f"tts_{idx:03d}_{k}.mp3"
            tts(text, lang, p)
            parts.append((p, gap[0] if gap else 0.25))
    except Exception as e:  # 네트워크 문제 등 → 무음으로 진행 (재생성 모드에선 중단)
        if os.getenv("TTS_STRICT") == "1":
            raise
        print(f"  [warn] TTS 실패, 무음 처리: {e}")
        return None
    out = work / f"audio_{idx:03d}.wav"
    inputs = sum((["-i", str(p)] for p, _ in parts), [])
    # TTS 앞뒤 무음 제거 후 문장 사이 간격. 부드럽게 시작하는 모음(아·어)이 잘리지 않게 낮은 기준 + 여유
    trim = "silenceremove=start_periods=1:start_threshold=-60dB:start_silence=0.08"
    chain = "".join(f"[{k}:a]aresample=44100,{trim},areverse,{trim},areverse,apad=pad_dur={g}[a{k}];"
                    for k, (_, g) in enumerate(parts))
    chain += "".join(f"[a{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1"
    if scene.lead:
        chain += f",adelay={int(scene.lead * 1000)}:all=1"
    chain += "[out]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", chain,
                    "-map", "[out]", "-ac", "2", str(out)], check=True)
    return out


def render_video(data, out_path: Path):
    work = out_path.parent / (out_path.stem + "_work")
    work.mkdir(parents=True, exist_ok=True)
    scenes = build_scenes(data)
    segs = []
    for i, sc in enumerate(scenes):
        img = work / f"scene_{i:03d}.png"
        sc.image.save(img)
        audio = make_audio(sc, i, work)
        dur = sc.duration
        if audio:
            dur = max(dur, _ffprobe_duration(audio) + sc.pad)   # lead는 오디오 안에 포함됨
        dur = math.ceil(dur * C.FPS - 1e-6) / C.FPS   # 프레임 단위로 맞춰 영상·소리 길이 일치
        # 장면 조각의 소리는 무압축(PCM) → 이어 붙일 때 AAC 경계 잡음/첫소리 잘림 방지
        seg = work / f"seg_{i:03d}.mov"
        a_in = ["-i", str(audio)] if audio else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-loop", "1", "-framerate", str(C.FPS), "-i", str(img), *a_in,
            "-t", f"{dur:.3f}", "-af", "apad", "-c:v", "libx264", "-tune", "stillimage",
            "-pix_fmt", "yuv420p", "-r", str(C.FPS), "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2",
            str(seg)], check=True)
        segs.append(seg)
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in segs))
    joined = work / "joined.mov"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", str(joined)], check=True)
    # 끝 0.6초 화면·소리 페이드아웃
    st = max(_ffprobe_duration(joined) - 0.6, 0)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined),
                    "-vf", f"fade=t=out:st={st:.2f}:d=0.6:color=white", "-af", f"afade=t=out:st={st:.2f}:d=0.6",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(out_path)], check=True)
    # 썸네일 = 첫 장면(인트로)과 같은 디자인 → 앱에서 첫 프레임을 골라도 동일
    thumb = out_path.with_name(out_path.stem + "_thumb.jpg")
    scenes[0].image.save(thumb, quality=95)
    shutil.rmtree(work, ignore_errors=True)
    total = _ffprobe_duration(out_path)
    print(f"  영상 생성: {out_path.name} ({total:.1f}s, {len(scenes)} scenes, tts={_engine['name']})")
    return out_path
