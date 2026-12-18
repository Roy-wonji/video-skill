#!/usr/bin/env bash
# usage: analyze_reel.sh <url_or_file> <workdir>
set -euo pipefail
SRC="$1"; OUT="${2:-./reel_work}"
mkdir -p "$OUT/frames"
if [[ -f "$SRC" ]]; then
  cp "$SRC" "$OUT/ref.mp4"
else
  command -v yt-dlp >/dev/null || pip install -q yt-dlp
  yt-dlp -f "mp4/best" -o "$OUT/ref.mp4" --no-playlist "$SRC"
fi
ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate,codec_type \
  -of json "$OUT/ref.mp4" > "$OUT/info.json"
# scene cuts
ffmpeg -hide_banner -i "$OUT/ref.mp4" -vf "select='gt(scene,0.3)',showinfo" -an -f null - 2>&1 \
  | grep -o 'pts_time:[0-9.]*' | cut -d: -f2 > "$OUT/scenes.txt" || true
# representative frames: first + each cut, fallback every 2s
if [[ -s "$OUT/scenes.txt" ]]; then
  ffmpeg -y -loglevel error -i "$OUT/ref.mp4" -vf "select='eq(n,0)+gt(scene,0.3)',scale=540:-2" -fps_mode vfr "$OUT/frames/f_%03d.jpg"
else
  ffmpeg -y -loglevel error -i "$OUT/ref.mp4" -vf "fps=0.5,scale=540:-2" "$OUT/frames/f_%03d.jpg"
fi
ffmpeg -y -loglevel error -i "$OUT/ref.mp4" -vn -ac 1 -ar 16000 "$OUT/audio.wav" || true
if command -v whisper >/dev/null; then
  whisper "$OUT/audio.wav" --model small --output_format txt --output_dir "$OUT" >/dev/null 2>&1 \
    && mv "$OUT/audio.txt" "$OUT/transcript.txt" || true
fi
echo "done: $OUT (frames: $(ls "$OUT/frames" | wc -l), cuts: $(wc -l < "$OUT/scenes.txt"))"
python3 "$(dirname "$0")/analyze_audio.py" "$OUT/audio.wav" "$OUT/audio.json" || true
