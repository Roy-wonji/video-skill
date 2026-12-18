#!/usr/bin/env bash
# 필요한 프로그램 자동 설치 (Mac/Linux). Claude가 알아서 실행합니다.
set -e
need() { command -v "$1" >/dev/null 2>&1; }
if ! need ffmpeg; then
  if need brew; then brew install ffmpeg
  elif need apt-get; then sudo apt-get update && sudo apt-get install -y ffmpeg fonts-nanum
  else echo "ffmpeg를 직접 설치해 주세요: https://ffmpeg.org"; exit 1; fi
fi
# 자막(drawtext)이 되는 ffmpeg인지 확인. Mac brew 기본 ffmpeg엔 drawtext가 없어 ffmpeg-full을 추가 설치
if ! ffmpeg -hide_banner -filters 2>/dev/null | grep -q ' drawtext '; then
  if need brew; then brew list ffmpeg-full >/dev/null 2>&1 || brew install ffmpeg-full
  else echo "자막 기능(drawtext)이 있는 ffmpeg가 필요해요"; fi
fi
# 한글 고딕/명조 글꼴 (자막용)
if [ "$(uname)" = "Darwin" ]; then
  need brew && (brew list --cask font-nanum-gothic >/dev/null 2>&1 || brew install --cask font-nanum-gothic font-nanum-myeongjo 2>/dev/null || true)
elif need apt-get; then
  fc-list | grep -qi nanum || sudo apt-get install -y fonts-nanum
fi
if need brew; then need yt-dlp || brew install yt-dlp; need gallery-dl || brew install gallery-dl
else need yt-dlp || pip3 install --user -q yt-dlp; need gallery-dl || pip3 install --user -q gallery-dl; fi
python3 -c "import librosa" 2>/dev/null || pip3 install --user -q librosa || echo "librosa 설치 실패 → 음악 빠르기(BPM) 분석만 건너뛰어요"
echo "준비 끝!"
