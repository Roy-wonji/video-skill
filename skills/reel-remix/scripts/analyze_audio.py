#!/usr/bin/env python3
"""audio.wav -> audio.json (BPM, 구간별 음량, 대역 에너지, 음악/목소리 추정). usage: analyze_audio.py audio.wav out.json"""
import sys, json
import numpy as np
try:
    import librosa
except ImportError:
    sys.exit("pip install librosa")
y, sr = librosa.load(sys.argv[1], sr=16000)
tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
S = np.abs(librosa.stft(y)); f = librosa.fft_frequencies(sr=sr)
band = lambda lo, hi: float(S[(f >= lo) & (f < hi)].mean())
rms = librosa.feature.rms(y=y)[0]; step = int(3 * sr / 512)
out = {"duration": len(y)/sr, "bpm": round(float(np.atleast_1d(tempo)[0]), 1),
       "beat_times": [round(float(t), 2) for t in librosa.frames_to_time(beats, sr=sr)],
       "bands": {"bass<250": band(0,250), "voice250-2k": band(250,2000), "high2k-8k": band(2000,8000)},
       "rms_per_3s": [round(float(rms[i:i+step].mean()), 3) for i in range(0, len(rms), step)],
       "note": "음악/목소리 분리는 추정 불가 -> 사용자가 음원을 지정하거나 직접 듣고 확인"}
json.dump(out, open(sys.argv[2], "w"), indent=1)
print("bpm", out["bpm"])
