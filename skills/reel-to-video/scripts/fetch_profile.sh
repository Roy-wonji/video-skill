#!/usr/bin/env bash
# usage: fetch_profile.sh <instagram_username> <outdir> [cookies.txt]
# 계정의 릴스 전체를 받아 analyze_reel.sh 로 일괄 분석. 인스타는 비로그인 시 429가 잦으므로 cookies.txt 권장.
set -euo pipefail
U="$1"; OUT="${2:-./profile_$U}"; COOKIES="${3:-}"
mkdir -p "$OUT"; A=()
[[ -n "$COOKIES" ]] && A=(--cookies "$COOKIES")
yt-dlp "${A[@]}" --no-warnings --sleep-interval 3 -o "$OUT/%(id)s.%(ext)s" --write-info-json \
  "https://www.instagram.com/$U/reels/"
for f in "$OUT"/*.mp4; do
  id=$(basename "$f" .mp4)
  bash "$(dirname "$0")/analyze_reel.sh" "$f" "$OUT/analysis_$id"
done
