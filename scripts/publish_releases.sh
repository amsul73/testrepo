#!/bin/bash
# output/의 결과물(mp4 + 썸네일 + 업로드 문구 txt)을 GitHub Releases로 올림. 같은 태그가 있으면 교체.
# 사용: scripts/publish_releases.sh [태그 접미사] [--prerelease]
set -e
SUFFIX="${1:-}"; EXTRA="${2:-}"

replace_release() {  # tag, 나머지는 gh release create 인자 (삭제 직후 재생성 충돌 대비 재시도)
  local tag="$1"; shift
  for try in 1 2 3 4 5; do
    gh release delete "$tag" -y --cleanup-tag 2>/dev/null || true
    sleep 3
    gh release create "$tag" "$@" && return 0
    echo "release create 실패($tag) → 재시도 $try"; sleep 10
  done
  return 1
}
shopt -s nullglob
D="$(TZ=Asia/Seoul date +%m/%d)"
mp3s=(output/voice_*.mp3)
if [ ${#mp3s[@]} -gt 0 ]; then
  replace_release voice-samples "${mp3s[@]}" --title "Voice samples (KO / EN)" --notes "Korean + English TTS samples" --prerelease
fi
for mp4 in output/*.mp4; do
  base="${mp4%.mp4}"; tag="$(basename "$base")$SUFFIX"
  replace_release "$tag" "$mp4" "${base}_thumb.jpg" "$base.txt" \
    --title "[$D] $(sed -n 2p "$base.txt")" --notes-file "$base.txt" $EXTRA
done
