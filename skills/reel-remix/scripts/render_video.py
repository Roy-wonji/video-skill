#!/usr/bin/env python3
"""Render scenes.json -> mp4 with ffmpeg. 9:16 default."""
import json, subprocess, sys, os, glob, tempfile

def font():
    for pat in ["/usr/share/fonts/**/Nanum*Bold*.ttf", "/usr/share/fonts/**/NotoSansCJK*Bold*",
                "/usr/share/fonts/**/NotoSansKR*", "/usr/share/fonts/**/wqy*.tt*", "/usr/share/fonts/**/*CJK*", "/usr/share/fonts/**/*.ttf"]:
        f = glob.glob(pat, recursive=True)
        if f: return f[0]
    return ""

def esc(t): return t.replace("\\","\\\\").replace(":","\\:").replace("'","\u2019").replace("%","\\%")

def main(path):
    base = os.path.dirname(os.path.abspath(path))
    cfg = json.load(open(path))
    st = {}
    if cfg.get("style") and os.path.exists(os.path.join(base, cfg["style"])):
        st = json.load(open(os.path.join(base, cfg["style"])))
    W, H = (1080, 1920) if st.get("aspect","9:16") == "9:16" else (1920, 1080)
    fps = st.get("fps", 30)
    cap = st.get("caption", {})
    size = cap.get("size", 64); color = cap.get("color", "#FFFFFF").lstrip("#")
    stroke = cap.get("stroke", "#000000").lstrip("#")
    ff = font(); tmp = tempfile.mkdtemp(); parts = []
    for i, s in enumerate(cfg["scenes"]):
        d = float(s["duration"]); out = f"{tmp}/s{i}.mp4"
        txt = os.path.join(tmp, f"t{i}.txt"); open(txt, "w").write(s.get("text",""))
        dt = (f"drawtext=fontfile='{ff}':textfile='{txt}':fontsize={size}:fontcolor=0x{color}:"
              f"borderw=4:bordercolor=0x{stroke}:x=(w-text_w)/2:y=h*0.72:line_spacing=12") if s.get("text") else "null"
        if s.get("media"):
            m = os.path.join(base, s["media"])
            if m.lower().endswith((".jpg",".jpeg",".png",".webp")):
                z = f"zoompan=z='min(zoom+0.0015,1.15)':d={int(d*fps)}:s={W}x{H}:fps={fps}" if s.get("zoom") else f"fps={fps}"
                vf = f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},{z},scale={W}:{H},{dt}"
                cmd = ["ffmpeg","-y","-loglevel","error","-loop","1","-t",str(d),"-i",m,"-vf",vf]
            else:
                vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps},{dt}"
                cmd = ["ffmpeg","-y","-loglevel","error","-t",str(d),"-i",m,"-vf",vf]
        else:
            bg = s.get("bg", "#111111").lstrip("#")
            cmd = ["ffmpeg","-y","-loglevel","error","-f","lavfi","-i",f"color=c=0x{bg}:s={W}x{H}:d={d}:r={fps}","-vf",dt]
        cmd += ["-an","-pix_fmt","yuv420p","-c:v","libx264",out]
        subprocess.run(cmd, check=True); parts.append(out)
    lst = f"{tmp}/list.txt"; open(lst,"w").write("".join(f"file '{p}'\n" for p in parts))
    out = os.path.join(base, cfg.get("out","out.mp4")); joined = f"{tmp}/joined.mp4"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",lst,"-c","copy",joined], check=True)
    a = cfg.get("audio")
    if a and os.path.exists(os.path.join(base, a)):
        vol = cfg.get("audio_volume", 0.35); total = sum(float(x["duration"]) for x in cfg["scenes"])
        af = f"volume={vol},afade=t=in:d=0.5,afade=t=out:st={max(total-1.2,0)}:d=1.2"
        vo = cfg.get("voiceover")  # 선택: 내레이션 파일, BGM을 자동으로 낮춤(ducking)
        if vo and os.path.exists(os.path.join(base, vo)):
            fc = f"[1:a]{af}[m];[2:a]apad,asplit[v1][v2];[m][v1]sidechaincompress=threshold=0.05:ratio=8[d];[d][v2]amix=inputs=2:normalize=0[a]"
            cmd = ["ffmpeg","-y","-loglevel","error","-i",joined,"-stream_loop","-1","-i",os.path.join(base,a),"-i",os.path.join(base,vo),
                   "-filter_complex",fc,"-map","0:v","-map","[a]","-t",str(total),"-c:v","copy","-c:a","aac",out]
        else:
            cmd = ["ffmpeg","-y","-loglevel","error","-i",joined,"-stream_loop","-1","-i",os.path.join(base,a),"-af",af,
                   "-t",str(total),"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac",out]
        subprocess.run(cmd, check=True)
    else:
        os.replace(joined, out)
    print("rendered", out)

if __name__ == "__main__": main(sys.argv[1])
