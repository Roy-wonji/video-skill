#!/usr/bin/env python3
"""usage: auto_captions.py <talk.mp4> <out.json> [줄당 최대 글자=16]
말하는 영상에서 음성 인식(단어 단위 시간)으로 '말과 딱 맞는' 원테이크 자막을 만든다.
결과는 render_video.py 원테이크 설정(base_media + captions). 인식 오타는 대본 보고 text만 고치고 duration은 그대로 둔다.
필요: mlx_whisper(Apple 실리콘) 또는 whisper CLI."""
import json, os, shutil, subprocess, sys, tempfile

src, out = sys.argv[1], sys.argv[2]
MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 16
GAP = 0.35  # 이만큼 쉬면 자막을 끊는다

tmp = tempfile.mkdtemp()
if shutil.which("mlx_whisper"):
    cmd = ["mlx_whisper", src, "--model", "mlx-community/whisper-large-v3-turbo"]
elif shutil.which("whisper"):
    cmd = ["whisper", src, "--model", "small"]
else:
    sys.exit("음성 인식 프로그램이 없어요. Mac: pipx install mlx-whisper / 그 외: pipx install openai-whisper")
subprocess.run(cmd + ["--language", "ko", "--word_timestamps" if cmd[0] == "whisper" else "--word-timestamps", "True",
                      "--output-format" if cmd[0] == "mlx_whisper" else "--output_format", "json",
                      "--output-dir" if cmd[0] == "mlx_whisper" else "--output_dir", tmp],
               check=True, stdout=subprocess.DEVNULL)
res = json.load(open(os.path.join(tmp, os.path.splitext(os.path.basename(src))[0] + ".json")))

# 단어 → 구 단위 자막 (글자 수·쉼·문장 경계에서 끊기)
groups, cur = [], []
for seg in res["segments"]:
    for w in seg.get("words", []):
        txt = w["word"].strip()
        if not txt:
            continue
        if cur:
            text = " ".join(x["word"].strip() for x in cur)
            if len(text) + 1 + len(txt) > MAX or w["start"] - cur[-1]["end"] > GAP:
                groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur); cur = []  # 문장(구간) 끝에서도 끊기

# whisper는 무음에도 말을 지어낼 때가 있다('다음 영상에서 만나요') → 실제 무음 구간에 80% 이상 걸친 자막은 버림
import re
sd = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", "silencedetect=noise=-40dB:d=0.3", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
ss = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", sd)]
se = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", sd)]
se += [1e9] * (len(ss) - len(se))  # 끝까지 무음
def silent_ratio(a, b):
    return sum(max(0, min(b, y) - max(a, x)) for x, y in zip(ss, se)) / max(b - a, 1e-3)
groups = [g for g in groups if silent_ratio(g[0]["start"], g[-1]["end"]) < 0.8]

# 같은 문장 안에서 5글자 이하로 남은 꼬리('있어요', '때문이에요')는 앞 자막에 붙여 너무 짧은 자막 방지
txt = lambda g: " ".join(x["word"].strip() for x in g)
merged = []
for g in groups:
    if merged and len(txt(g)) <= 5 and g[0]["start"] - merged[-1][-1]["end"] <= GAP and len(txt(merged[-1] + g)) <= MAX + 6:
        merged[-1] = merged[-1] + g
    else:
        merged.append(g)
groups = merged

# 절대시간 타임라인: 말 시작에 자막 등장, 다음 말 전까지(최대 말 끝+0.6초) 유지, 빈 구간은 자막 없음
caps, t = [], 0.0
for i, g in enumerate(groups):
    s, e = max(g[0]["start"], t), g[-1]["end"]
    nxt = groups[i + 1][0]["start"] if i + 1 < len(groups) else e + 0.3
    end = max(min(nxt, e + 0.6), min(s + 0.4, nxt))  # 최소 0.4초 보장하되 다음 말 시작은 넘지 않음(싱크 밀림 방지)
    if s - t > 0.05:
        gap = round(s - t, 2); caps.append({"text": "", "duration": gap}); t += gap
    dur = round(end - t, 2); caps.append({"text": " ".join(x["word"].strip() for x in g).rstrip(".,"), "duration": dur}); t += dur
# 마지막 말 뒤 ~ 영상 끝까지 자막 없이 채우기 (영상 뒷부분 잘림 방지)
total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))
if total - t > 0.05:
    caps.append({"text": "", "duration": round(total - t, 2)})
fixed = caps
json.dump({"base_media": os.path.relpath(src, os.path.dirname(os.path.abspath(out))), "cap": "bold", "y": 0.64,
           "audio": "", "captions": fixed, "out": "out.mp4"}, open(out, "w"), ensure_ascii=False, indent=1)
print(f"자막 {sum(1 for c in fixed if c['text'])}개 → {out} (인식 오타는 text만 고치세요)")
