#!/usr/bin/env python3
"""scenes.json -> 고급 느낌 mp4 (움직이는 그라데이션, 줄별 등장 자막, 번호 뱃지, 전환효과, 비네팅/그레인, BGM 페이드).
scene 필드: text(\\n 줄바꿈), duration, colors[2](배경 그라데이션), accent, num(큰 번호), media(이미지/영상, 있으면 배경 대신 사용), zoom"""
import json, subprocess, sys, os, glob, tempfile

W, H = 1080, 1920
TRANS = ["fade", "slideleft", "circleopen", "wipeup", "slideright", "fadeblack"]
T = 0.35  # 전환 길이

def font():
    for pat in ["/usr/share/fonts/**/Nanum*Bold*.ttf", "/usr/share/fonts/**/NotoSansCJK*Bold*", "/usr/share/fonts/**/NotoSansKR*",
                "/usr/share/fonts/**/wqy*.tt*", "/usr/share/fonts/**/*CJK*", "/usr/share/fonts/**/*.ttf"]:
        f = glob.glob(pat, recursive=True)
        if f: return f[0]
    return ""

def run(cmd): subprocess.run(cmd, check=True)

def make_clip(i, s, length, st, ff, tmp, base, fps):
    c0, c1 = (s.get("colors") or [s.get("bg", "#1a1a2e"), "#16213e"])[:2]
    accent = s.get("accent", "#FFE066").lstrip("#")
    cap = st.get("caption", {}); size = cap.get("size", 100)
    chain = []
    if s.get("media"):
        m = os.path.join(base, s["media"])
        zoom = f"zoompan=z='min(zoom+0.0012,1.12)':d={int(length*fps)}:s={W}x{H}:fps={fps}," if s.get("zoom", True) and m.lower().endswith((".jpg",".jpeg",".png",".webp")) else ""
        pre = ["-loop","1","-t",str(length),"-i",m] if zoom else ["-t",str(length),"-i",m]
        chain.append(f"scale={W*2 if zoom else W}:{H*2 if zoom else H}:force_original_aspect_ratio=increase,crop={W*2 if zoom else W}:{H*2 if zoom else H},{zoom}scale={W}:{H},fps={fps}")
        chain.append("eq=brightness=-0.12")  # 자막 가독성용 살짝 어둡게
    else:
        pre = ["-f","lavfi","-i",f"gradients=s={W}x{H}:r={fps}:c0={c0.lstrip('#')}:c1={c1.lstrip('#')}:x0=0:y0=0:x1={W}:y1={H}:speed=0.04:d={length}"]
        chain.append("format=yuv420p")
    lines = [l for l in s.get("text", "").split("\n") if l]
    n = len(lines)
    y0 = int(H * 0.5 - (n * size * 1.35) / 2)
    for k, line in enumerate(lines):
        tf = os.path.join(tmp, f"c{i}_{k}.txt"); open(tf, "w").write(line)
        a = f"min(1,max(0,(t-{0.15+k*0.14})/0.28))"
        y = f"{y0 + int(k*size*1.35)}+(1-{a})*50"
        # 그림자 → 본문 (부드러운 입체감)
        for off, col, al in [(8, "000000", "0.45"), (0, "FFFFFF", "1")]:
            chain.append(f"drawtext=fontfile='{ff}':textfile='{tf}':fontsize={size}:fontcolor=0x{col}:alpha='{a}*{al}':"
                         f"x=(w-text_w)/2+{off}:y='{y}+{off}':borderw={0 if off else 5}:bordercolor=0x000000@0.5")
    if s.get("num"):
        tf = os.path.join(tmp, f"n{i}.txt"); open(tf, "w").write(str(s["num"]))
        chain.append(f"drawtext=fontfile='{ff}':textfile='{tf}':fontsize=210:fontcolor=0x{accent}:alpha='min(1,t/0.3)*0.95':x=(w-text_w)/2:y='{int(H*0.17)}-(1-min(1,t/0.3))*40':borderw=3:bordercolor=0x000000@0.25")
        chain.append(f"drawbox=x=(iw-160)/2:y={int(H*0.17)+250}:w=160:h=10:color=0x{accent}@0.95:t=fill")
    chain += ["vignette=PI/5", "noise=alls=4:allf=t", "format=yuv420p"]
    out = f"{tmp}/s{i}.mp4"
    run(["ffmpeg","-y","-loglevel","error",*pre,"-vf",",".join(chain),"-r",str(fps),"-an","-c:v","libx264","-crf","20","-preset","veryfast",out])
    return out

def main(path):
    base = os.path.dirname(os.path.abspath(path)); cfg = json.load(open(path))
    st = json.load(open(os.path.join(base, cfg["style"]))) if cfg.get("style") and os.path.exists(os.path.join(base, cfg["style"])) else {}
    fps = st.get("fps", 30); ff = font(); tmp = tempfile.mkdtemp()
    sc = cfg["scenes"]; durs = [float(s["duration"]) for s in sc]; total = sum(durs)
    clips = [make_clip(i, s, d + (T if i < len(sc)-1 else 0), st, ff, tmp, base, fps) for i, (s, d) in enumerate(zip(sc, durs))]
    out = os.path.join(base, cfg.get("out", "out.mp4")); joined = f"{tmp}/joined.mp4"
    if len(clips) == 1:
        run(["ffmpeg","-y","-loglevel","error","-i",clips[0],"-c:v","libx264","-crf","23","-pix_fmt","yuv420p",joined])
    else:
        inp = sum([["-i", c] for c in clips], []); fc = []; prev = "0:v"; acc = 0.0
        for k in range(1, len(clips)):
            acc += durs[k-1]
            lab = f"v{k}"
            fc.append(f"[{prev}][{k}:v]xfade=transition={TRANS[(k-1)%len(TRANS)]}:duration={T}:offset={acc:.3f}[{lab}]"); prev = lab
        run(["ffmpeg","-y","-loglevel","error",*inp,"-filter_complex",";".join(fc),"-map",f"[{prev}]","-c:v","libx264","-crf","23","-preset","medium","-pix_fmt","yuv420p","-movflags","+faststart",joined])
    a = cfg.get("audio")
    if a and os.path.exists(os.path.join(base, a)):
        ap = os.path.join(base, a); af = f"volume={cfg.get('audio_volume',0.35)},afade=t=in:d=0.5,afade=t=out:st={max(total-1.2,0)}:d=1.2"
        vo = cfg.get("voiceover"); vp = os.path.join(base, vo) if vo else None
        if vp and os.path.exists(vp):
            fc = f"[1:a]{af}[m];[2:a]apad,asplit[v1][v2];[m][v1]sidechaincompress=threshold=0.05:ratio=8[d];[d][v2]amix=inputs=2:normalize=0[a]"
            cmd = ["ffmpeg","-y","-loglevel","error","-i",joined,"-stream_loop","-1","-i",ap,"-i",vp,"-filter_complex",fc,"-map","0:v","-map","[a]","-t",f"{total:.3f}","-c:v","copy","-c:a","aac",out]
        else:
            cmd = ["ffmpeg","-y","-loglevel","error","-i",joined,"-stream_loop","-1","-i",ap,"-af",af,"-t",f"{total:.3f}","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac",out]
        run(cmd)
    else:
        os.replace(joined, out)
    print("rendered", out)

if __name__ == "__main__": main(sys.argv[1])
