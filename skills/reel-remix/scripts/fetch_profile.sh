#!/usr/bin/env bash
# usage: fetch_profile.sh <instagram_username> <outdir> [로그인: chrome|safari|firefox|edge|brave|Dia|Arc|cookies.txt] [개수=30]
# 계정 릴스를 최근 순으로 받아(게시글·좋아요 메타데이터 포함) analyze_reel.sh 로 일괄 분석.
# 인스타는 비로그인 계정 조회를 막으므로, 사용자가 로그인해 둔 브라우저를 지정한다.
set -euo pipefail
U="$1"; OUT="${2:-./profile_$U}"; LOGIN="${3:-chrome}"; N="${4:-30}"
HERE="$(cd "$(dirname "$0")" && pwd)"
command -v gallery-dl >/dev/null || { command -v brew >/dev/null && brew install gallery-dl || pip3 install --user -q gallery-dl; }
mkdir -p "$OUT"; A=(); TMPC=""
case "$LOGIN" in
  *.txt) A=(--cookies "$LOGIN") ;;
  chrome|chromium|safari|firefox|edge|brave|opera|vivaldi) A=(--cookies-from-browser "$LOGIN") ;;
  *)  # Dia, Arc 등 Chromium 계열 → instagram 쿠키만 꺼내 쓰기
      python3 -c "import cryptography" 2>/dev/null || pip3 install --user -q cryptography
      TMPC="$(mktemp)"; python3 "$HERE/export_cookies.py" "$LOGIN" "$TMPC"; A=(--cookies "$TMPC") ;;
esac
gallery-dl "${A[@]}" --range "1-$N" --sleep 3-6 --sleep-request 2-4 --write-metadata \
  -D "$OUT/reels" -f '{shortcode}.{extension}' "https://www.instagram.com/$U/reels/"
[[ -n "$TMPC" ]] && rm -f "$TMPC"  # 이번에 꺼낸 쿠키만 삭제
for f in "$OUT"/reels/*.mp4; do
  id=$(basename "$f" .mp4)
  [[ -d "$OUT/analysis_$id" ]] || bash "$HERE/analyze_reel.sh" "$f" "$OUT/analysis_$id"
done
# 한눈에 보기: 날짜 · 좋아요 · 길이 · 컷 수 · 게시글 첫 줄
python3 "$HERE/profile_summary.py" "$OUT"
