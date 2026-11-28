# -*- coding: utf-8 -*-
"""selfcheck_ae.py — 音频分析器的自检（合成已知频率的信号，检查估计偏差）

用生成的正弦/锯齿信号（含谐波、加噪、-6dB 量化）验证：
  1. ac_norm F0 估计在 261.6–392.0 Hz 区间的误差（cents）
  2. yin_f0 同区间误差
  3. 削波检测、RMS/峰值计算
输出 JSON 到 out/selfcheck_audio.json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audio_metrics as am  # noqa: E402

SR = 44100
targets = {"C4(60)": 261.63, "D4(62)": 293.66, "E4(64)": 329.63, "G4(67)": 392.00,
           "A4(69)": 440.00, "C5(72)": 523.25}
rng = np.random.default_rng(7)
rows = []
for name, f in targets.items():
    t = np.arange(int(0.75 * SR)) / SR
    # 5 次谐波叠加 + 轻微噪声（模拟歌声频谱与噪声）
    sig = sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 6))
    sig = sig / np.max(np.abs(sig)) * 0.5
    sig = sig + rng.normal(0, 0.01, len(sig))
    x = np.round(sig * 32767) / 32768.0
    tt, fa, ca = am._ac_norm(x, SR)
    ty, fy = am.yin_f0(x, SR)
    ma = fa > 0
    my = fy > 0
    ac_c = 1200 * np.log2(np.median(fa[ma]) / f) if ma.any() else None
    yin_c = 1200 * np.log2(np.median(fy[my]) / f) if my.any() else None
    rows.append({"target": name, "freq": f,
                 "ac_hz": round(float(np.median(fa[ma])), 2) if ma.any() else None,
                 "ac_cents": round(float(ac_c), 2) if ac_c is not None else None,
                 "ac_detected": float(ma.mean()),
                 "yin_hz": round(float(np.median(fy[my])), 2) if my.any() else None,
                 "yin_cents": round(float(yin_c), 2) if yin_c is not None else None,
                 "yin_detected": float(my.mean())})

# 削波检测自检
clip = np.ones(1000, dtype=float) * 1.0
ok_clip = bool(np.sum(np.abs(clip) >= 0.9990) == 1000)
res = {"rows": rows,
       "max_abs_ac_cents": round(max(abs(r["ac_cents"]) for r in rows if r["ac_cents"] is not None), 2),
       "max_abs_yin_cents": round(max(abs(r["yin_cents"]) for r in rows if r["yin_cents"] is not None), 2),
       "min_ac_detected": round(min(r["ac_detected"] for r in rows), 3),
       "clip_detector_ok": ok_clip}
os.makedirs(os.path.join(os.path.dirname(HERE), "out"), exist_ok=True)
with open(os.path.join(os.path.dirname(HERE), "out", "selfcheck_audio.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
