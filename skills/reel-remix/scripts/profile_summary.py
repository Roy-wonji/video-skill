#!/usr/bin/env python3
"""usage: profile_summary.py <outdir> → <outdir>/summary.tsv (날짜·좋아요·길이·컷 수·게시글 첫 줄)"""
import json, glob, os, sys
o = sys.argv[1]; rows = []
for m in glob.glob(f"{o}/reels/*.mp4.json"):
    d = json.load(open(m)); sc = d["shortcode"]; a = f"{o}/analysis_{sc}"
    dur = json.load(open(f"{a}/info.json"))["format"]["duration"] if os.path.exists(f"{a}/info.json") else "?"
    cuts = sum(1 for _ in open(f"{a}/scenes.txt")) if os.path.exists(f"{a}/scenes.txt") else "?"
    rows.append((d["date"][:10], sc, d.get("likes"), round(float(dur), 1) if dur != "?" else dur, cuts, (d.get("description") or "").split("\n")[0][:50]))
with open(f"{o}/summary.tsv", "w") as f:
    f.write("date\tid\tlikes\tsec\tcuts\tfirst_line\n")
    for r in sorted(rows): f.write("\t".join(map(str, r)) + "\n")
print(f"{len(rows)}개 → {o}/summary.tsv")
