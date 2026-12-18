#!/usr/bin/env python3
"""scenes.json -> 고급 느낌 mp4 (움직이는 그라데이션, 줄별 등장 자막, 번호 뱃지, 전환효과, 비네팅/그레인, BGM 페이드).
scene 필드: cap(bold|hook|serif|soft), y(자막 세로 위치 0~1), transition(cut|fade|slideleft…), speed(0.5=슬로), start(클립 시작초), text(\\n 줄바꿈), duration, colors[2](배경 그라데이션), accent, num(큰 번호), media(이미지/영상, 있으면 배경 대신 사용), zoom"""
import json, subprocess, sys, os, glob, tempfile

W, H = 1080, 1920
TRANS = ["fade", "slideleft", "circleopen", "wipeup", "slideright", "fadeblack"]
T = 0.35  # 전환 길이

def _ffmpeg():
    """자막(drawtext)이 되는 ffmpeg 찾기. brew 기본 ffmpeg엔 drawtext가 없어 ffmpeg-full 우선"""
    import shutil
    for c in ["/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg", "/usr/local/opt/ffmpeg-full/bin/ffmpeg", shutil.which("ffmpeg") or "ffmpeg"]:
        if os.path.exists(c) or c == "ffmpeg":
            out = subprocess.run([c, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
            if " drawtext " in out: return c
    sys.exit("자막 기능(drawtext)이 있는 ffmpeg가 없어요. Mac: brew install ffmpeg-full / Linux: apt install ffmpeg")
FF = _ffmpeg()

def font():
    for pat in ["/usr/share/fonts/**/NanumGothicBold.ttf", "/Library/Fonts/NanumGothicBold.ttf", os.path.expanduser("~/Library/Fonts/NanumGothicBold.ttf"), "/usr/share/fonts/**/Nanum*Bold*.ttf", "/usr/share/fonts/**/NotoSansCJK*Bold*", "/usr/share/fonts/**/NotoSansKR*",
                "/usr/share/fonts/**/wqy*.tt*", "/usr/share/fonts/**/*CJK*", "/System/Library/Fonts/AppleSDGothicNeo.ttc", "/usr/share/fonts/**/*.ttf"]:
        f = glob.glob(pat, recursive=True)
        if f: return f[0]
    return ""

def serif_font():
    for pat in ["/usr/share/fonts/**/NanumMyeongjo*Bold*.ttf", os.path.expanduser("~/Library/Fonts/NanumMyeongjoBold.ttf"), "/Library/Fonts/NanumMyeongjoBold.ttf", "/usr/share/fonts/**/NanumMyeongjo*.ttf", "/usr/share/fonts/**/NotoSerifCJK*", "/usr/share/fonts/**/NotoSerifKR*"]:
        f = glob.glob(pat, recursive=True)
        if f: return f[0]
    return font()

# 자막 스타일: bold(기본, 흰+검정 외곽선) / hook(핑크+흰 글로우, 크게) / serif(명조 강조) / soft(얇고 외곽선 없음)
CAP = {"bold": dict(scale=1.0, color="FFFFFF", border=5, bcolor="000000@0.5", shadow=0.45),
       "hook": dict(scale=1.15, color="FF5FA2", border=7, bcolor="FFFFFF@0.85", shadow=0.25),
       "serif": dict(scale=0.95, color="FFFFFF", border=2, bcolor="000000@0.35", shadow=0.35, serif=True),
       "soft": dict(scale=0.8, color="FFFFFF", border=0, bcolor="000000@0", shadow=0.35),
       "title": dict(scale=1.2, color="FFFFFF", border=8, bcolor="000000@0.9", shadow=0.3)}  # 타이틀 카드(첫 장면 큰 제목)
HL = "FFD400"  # '*'로 시작하는 줄 = 노랑 강조 (예: "*기본드라이")

def fit(size, line):
    """한 줄이 화면 폭 88%를 넘지 않게 글자 크기 줄이기 (한글 1em, 영문·숫자 0.6em, 공백 0.35em)"""
    em = sum(0.35 if ch == " " else 0.6 if ord(ch) < 128 else 1.0 for ch in clean(line))
    return max(12, min(size, int(W * 0.88 / max(em, 1))))

def line_color(line, cs):
    return (line[1:], HL) if line.startswith("*") else (line, cs["color"])

def title_filters(title, ff, tmp):
    """영상 내내 상단에 고정되는 제목 (정보형 릴스). '\n'으로 2줄, '*'줄은 노랑"""
    out = []
    for k, line in enumerate([l for l in (title or "").split("\n") if l]):
        line, col = line_color(line, {"color": "FFFFFF"})
        tf = os.path.join(tmp, f"title{k}.txt"); open(tf, "w").write(clean(line))
        out.append(f"drawtext=fontfile='{ff}':textfile='{tf}':fontsize={fit(62, line)}:fontcolor=0x{col}:x=(w-text_w)/2:y={int(H*0.05)+k*84}:borderw=7:bordercolor=0x000000")
    return out

import re
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
def clean(t):
    """drawtext는 컬러 이모지를 못 그림 → 이모지는 빼고 하트류는 ♥로"""
    t = re.sub("[\U0001F493-\U0001F49F\u2764\U0001F9E1\U0001F90D\U0001F90E\U0001F5A4]", "\x00", t)
    return _EMOJI.sub("", t).replace("\x00", "♥").strip()

def run(cmd): subprocess.run(cmd, check=True)

def make_clip(i, s, length, st, ff, tmp, base, fps):
    c0, c1 = (s.get("colors") or [s.get("bg", "#1a1a2e"), "#16213e"])[:2]
    accent = s.get("accent", "#FFE066").lstrip("#")
    cap = st.get("caption", {}); size = cap.get("size", 100)
    chain = []
    if s.get("media"):
        m = os.path.join(base, s["media"])
        zoom = f"zoompan=z='min(zoom+0.0012,1.12)':d={int(length*fps)}:s={W}x{H}:fps={fps}," if s.get("zoom", True) and m.lower().endswith((".jpg",".jpeg",".png",".webp")) else ""
        sp = float(s.get("speed", 1))  # 0.5 = 슬로모션
        pre = ["-loop","1","-t",str(length),"-i",m] if zoom else (["-ss",str(s.get("start",0)),"-t",str(length*sp),"-i",m])
        chain.append(f"scale={W*2 if zoom else W}:{H*2 if zoom else H}:force_original_aspect_ratio=increase,crop={W*2 if zoom else W}:{H*2 if zoom else H},{zoom}scale={W}:{H},fps={fps}")
        if not zoom and sp != 1: chain.append(f"setpts=PTS/{sp},trim=duration={length},setpts=PTS-STARTPTS")
        chain.append("eq=brightness=-0.06")  # 자막 가독성용 살짝 어둡게
    else:
        pre = ["-f","lavfi","-i",f"gradients=s={W}x{H}:r={fps}:c0={c0.lstrip('#')}:c1={c1.lstrip('#')}:x0=0:y0=0:x1={W}:y1={H}:speed=0.04:d={length}"]
        chain.append("format=yuv420p")
    lines = [l for l in s.get("text", "").split("\n") if l]
    n = len(lines)
    cs = CAP.get(s.get("cap", st.get("cap", "bold")), CAP["bold"])
    size = int(size * cs["scale"]); cf = serif_font() if cs.get("serif") else ff
    ypos = float(s.get("y", 0.68 if s.get("media") else 0.5))
    y0 = int(H * ypos - (n * size * 1.35) / 2)
    for k, line in enumerate(lines):
        line, lc = line_color(line, cs); ls = fit(size, line)
        tf = os.path.join(tmp, f"c{i}_{k}.txt"); open(tf, "w").write(clean(line))
        a = "1" if i == 0 else f"min(1,max(0,(t-{0.15+k*0.14})/0.28))"  # 훅은 첫 프레임부터 보이게
        y = f"{y0 + int(k*size*1.35)}+(1-{a})*50"
        # 그림자 → 본문 (부드러운 입체감)
        for off, col, al in [(8, "000000", cs["shadow"]), (0, lc, "1")]:
            chain.append(f"drawtext=fontfile='{cf}':textfile='{tf}':fontsize={ls}:fontcolor=0x{col}:alpha='{a}*{al}':"
                         f"x=(w-text_w)/2+{off}:y='{y}+{off}':borderw={0 if off else cs['border']}:bordercolor=0x{cs['bcolor']}")
    if s.get("num"):
        tf = os.path.join(tmp, f"n{i}.txt"); open(tf, "w").write(str(s["num"]))
        chain.append(f"drawtext=fontfile='{ff}':textfile='{tf}':fontsize=210:fontcolor=0x{accent}:alpha='min(1,t/0.3)*0.95':x=(w-text_w)/2:y='{int(H*0.17)}-(1-min(1,t/0.3))*40':borderw=3:bordercolor=0x000000@0.25")
        chain.append(f"drawbox=x=(iw-160)/2:y={int(H*0.17)+250}:w=160:h=10:color=0x{accent}@0.95:t=fill")
    chain += title_filters(s.get("title", st.get("_title")), ff, tmp)
    chain += (["vignette=PI/5", "noise=alls=4:allf=t"] if not s.get("media") else []) + ["format=yuv420p"]
    out = f"{tmp}/s{i}.mp4"
    run([FF,"-y","-loglevel","error",*pre,"-vf",",".join(chain),"-r",str(fps),"-an","-c:v","libx264","-crf","16","-preset","veryfast",out])
    return out

def render_onetake(cfg, st, base, tmp, ff, fps):
    """원테이크 영상 하나 위에 자막만 시간대별로 얹기 (토킹헤드용).
    cfg: base_media, title(상단 고정 제목), captions[{text,duration,cap,y,pip(참고 사진: 그 자막 동안 왼쪽 아래에 작게)}]"""
    m = os.path.join(base, cfg["base_media"]); size0 = st.get("caption", {}).get("size", 84)
    t0 = float(cfg.get("start", 0)); total = sum(float(c["duration"]) for c in cfg["captions"])
    grade = ",eq=contrast=1.04:saturation=1.06:brightness=0.01" if cfg.get("grade", True) else ""
    fc = [f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps}{grade}[b0]"]
    inputs, cur, t = [], "b0", 0.0
    for c in cfg["captions"]:  # 1) 참고 사진(PiP) 먼저
        d = float(c["duration"])
        if c.get("pip"):
            k = len(inputs) // 6 + 1
            inputs += ["-loop", "1", "-t", f"{total:.2f}", "-i", os.path.join(base, c["pip"])]
            fc.append(f"[{k}:v]scale={int(W*0.42)}:-2[p{k}]")
            fc.append(f"[{cur}][p{k}]overlay=x=0:y={int(H*0.72)}:enable='between(t,{t:.2f},{t+d:.2f})'[b{k}]"); cur = f"b{k}"
        t += d
    chain, t = [], 0.0
    for i, c in enumerate(cfg["captions"]):  # 2) 자막은 PiP 위에
        d = float(c["duration"]); cs = CAP.get(c.get("cap", cfg.get("cap", "bold")), CAP["bold"])
        size = int(size0 * cs["scale"] * 0.85); cf = serif_font() if cs.get("serif") else ff
        text, lc = line_color(c.get("text", ""), cs); size = fit(size, text)
        if not clean(text): t += d; continue  # 말 없는 구간

        tf = os.path.join(tmp, f"o{i}.txt"); open(tf, "w").write(clean(text))
        a = "1" if t == 0 else f"min(1,(t-{t:.2f})/0.15)"; y = int(H * float(c.get("y", cfg.get("y", 0.66))))
        en = f"between(t,{t:.2f},{t+d:.2f})"
        for off, col, al in [(6, "000000", cs["shadow"]), (0, lc, "1")]:
            chain.append(f"drawtext=fontfile='{cf}':textfile='{tf}':fontsize={size}:fontcolor=0x{col}:alpha='{a}*{al}':enable='{en}':"
                         f"x=(w-text_w)/2+{off}:y={y}+{off}:borderw={0 if off else cs['border']}:bordercolor=0x{cs['bcolor']}")
        t += d
    chain += title_filters(cfg.get("title"), ff, tmp) + ["format=yuv420p"]  # 3) 상단 고정 제목
    fc.append(f"[{cur}]" + ",".join(chain) + "[vout]")
    out = f"{tmp}/joined.mp4"
    run([FF,"-y","-loglevel","error","-ss",str(t0),"-t",f"{t:.3f}","-i",m,*inputs,"-filter_complex",";".join(fc),
         "-map","[vout]","-c:v","libx264","-crf","18","-preset","medium",out])
    return out, t

def main(path):
    base = os.path.dirname(os.path.abspath(path)); cfg = json.load(open(path))
    st = json.load(open(os.path.join(base, cfg["style"]))) if cfg.get("style") and os.path.exists(os.path.join(base, cfg["style"])) else {}
    fps = st.get("fps", 30); ff = font(); tmp = tempfile.mkdtemp()
    if cfg.get("base_media"):
        joined, total = render_onetake(cfg, st, base, tmp, ff, fps)
        return finish(cfg, base, joined, total)
    sc = cfg["scenes"]; durs = [float(s["duration"]) for s in sc]; total = sum(durs)
    clips = [make_clip(i, s, d + (T if i < len(sc)-1 else 0), st, ff, tmp, base, fps) for i, (s, d) in enumerate(zip(sc, durs))]
    out = os.path.join(base, cfg.get("out", "out.mp4")); joined = f"{tmp}/joined.mp4"
    if len(clips) == 1:
        run([FF,"-y","-loglevel","error","-i",clips[0],"-c:v","libx264","-crf","18","-pix_fmt","yuv420p",joined])
    else:
        inp = sum([["-i", c] for c in clips], []); fc = []; prev = "0:v"; acc = 0.0
        for k in range(1, len(clips)):
            acc += durs[k-1]
            lab = f"v{k}"
            tr = sc[k].get("transition", cfg.get("transition", TRANS[(k-1)%len(TRANS)]))
            if tr == "cut":  # 하드 컷: 아주 짧은 fade
                fc.append(f"[{prev}][{k}:v]xfade=transition=fade:duration=0.04:offset={acc:.3f}[{lab}]")
            else:
                fc.append(f"[{prev}][{k}:v]xfade=transition={tr}:duration={T}:offset={acc:.3f}[{lab}]")
            prev = lab
        run([FF,"-y","-loglevel","error",*inp,"-filter_complex",";".join(fc),"-map",f"[{prev}]","-c:v","libx264","-crf","18","-preset","medium","-pix_fmt","yuv420p",joined])
    return finish(cfg, base, joined, total)

LN = "loudnorm=I=-14:TP=-1.5:LRA=11"  # 릴스 기준 음량(-14 LUFS)으로 맞추기
FS = ["-movflags", "+faststart"]

def finish(cfg, base, joined, total):
    out = os.path.join(base, cfg.get("out", "out.mp4"))
    a = cfg.get("audio")
    if cfg.get("base_media") and cfg.get("keep_voice", True) and not a:
        # 원본 목소리 유지
        m = os.path.join(base, cfg["base_media"])
        run([FF,"-y","-loglevel","error","-i",joined,"-ss",str(cfg.get("start",0)),"-i",m,"-map","0:v","-map","1:a?","-t",f"{total:.3f}","-c:v","copy","-af",LN,"-c:a","aac","-ar","48000",*FS,out])
        print("rendered", out); return
    if a and os.path.exists(os.path.join(base, a)):
        ap = os.path.join(base, a); af = f"volume={cfg.get('audio_volume',0.35)},afade=t=in:d=0.5,afade=t=out:st={max(total-1.2,0)}:d=1.2"
        vo = cfg.get("voiceover") or (cfg.get("base_media") if cfg.get("keep_voice", True) else None)  # 원테이크면 원본 목소리 위에 BGM을 낮게
        vp = os.path.join(base, vo) if vo else None
        if vp and not subprocess.run(["ffprobe","-v","error","-select_streams","a","-show_entries","stream=index","-of","csv=p=0",vp],capture_output=True,text=True).stdout.strip(): vp = None
        if vp and os.path.exists(vp):
            fc = f"[1:a]{af}[m];[2:a]apad,asplit[v1][v2];[m][v1]sidechaincompress=threshold=0.05:ratio=8[d];[d][v2]amix=inputs=2:normalize=0,{LN}[a]"
            cmd = [FF,"-y","-loglevel","error","-i",joined,"-stream_loop","-1","-i",ap,"-i",vp,"-filter_complex",fc,"-map","0:v","-map","[a]","-t",f"{total:.3f}","-c:v","copy","-c:a","aac","-ar","48000",*FS,out]
        else:
            cmd = [FF,"-y","-loglevel","error","-i",joined,"-stream_loop","-1","-i",ap,"-af",f"{af},{LN}","-t",f"{total:.3f}","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-ar","48000",*FS,out]
        run(cmd)
    else:
        run([FF,"-y","-loglevel","error","-i",joined,"-c","copy",*FS,out])
    print("rendered", out)

if __name__ == "__main__": main(sys.argv[1])
