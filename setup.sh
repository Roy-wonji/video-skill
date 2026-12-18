#!/usr/bin/env bash
# 필요한 프로그램 자동 설치 (Mac/Linux). Claude가 알아서 실행합니다.
set -e
need() { command -v "$1" >/dev/null 2>&1; }
if ! need ffmpeg; then
  if need brew; then brew install ffmpeg
  elif need apt-get; then sudo apt-get update && sudo apt-get install -y ffmpeg fonts-nanum
  else echo "ffmpeg를 직접 설치해 주세요: https://ffmpeg.org"; exit 1; fi
fi
# 한글 고딕/명조 글꼴 (자막용)
if [ "$(uname)" = "Darwin" ]; then
  need brew && (brew list --cask font-nanum-gothic >/dev/null 2>&1 || brew install --cask font-nanum-gothic font-nanum-myeongjo 2>/dev/null || true)
elif need apt-get; then
  fc-list | grep -qi nanum || sudo apt-get install -y fonts-nanum
fi
need yt-dlp || pip3 install -q yt-dlp
python3 -c "import librosa" 2>/dev/null || pip3 install -q librosa
echo "준비 끝!"
