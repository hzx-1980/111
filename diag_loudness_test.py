# -*- coding: utf-8 -*-
"""stage3/loudness_test.py — 零渲染的「温/响版本音质是否等价」实验

【这个脚本会写出音频文件】写到 stage3/，不碰 out/ 下的任何原始产物。
目的：把用户手做的「温和版」(峰值归一到 0.205) 与
      「专家做法」(中值 RMS 归一到 -16 dBFS，峰值约 0.72)
放在同一把尺子上比较。若二者相对频谱一致，则说明
「过响」只是增益问题，但「小音量听更好」不是因为它更清楚，而是因为
整体电平从 +14 dB RMS 的位置被拉到了人耳舒适区。

注意：不做任何压缩/限幅/均衡，只做线性增益 + 去 DC（避免引入新的听感变量）。
"""
import json
import sys
import wave

import numpy as np

SR = 44100


def read(p):
    with wave.open(p, "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0


def write(p, x, sr=SR):
    q = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(q.tobytes())


def spec_rel(x):
    x = x - np.mean(x)
    n = 1 << int(np.ceil(np.log2(len(x))))
    P = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    tot = P[f > 20].sum()
    out = {}
    for a, b in [(20, 200), (200, 1000), (1000, 4000), (4000, 8000), (8000, 16000)]:
        out[f"{a}-{b}"] = round(100 * P[(f >= a) & (f < b)].sum() / tot, 3)
    return out


def main(argv):
    src = argv[1]
    x = read(src)
    x0 = x - np.mean(x)
    rms = np.sqrt(np.mean(x0 ** 2))
    res = {"src": src, "src_rms_dbfs": round(20 * np.log10(rms), 2),
           "src_peak": round(float(np.max(np.abs(x0))), 5),
           "src_dc": round(float(np.mean(x)), 5),
           "src_crest_db": round(20 * np.log10(np.max(np.abs(x0)) / rms), 2)}

    # 目标 1：等价于用户温和版（峰值 0.205）
    g1 = 0.205 / np.max(np.abs(x0))
    y1 = x0 * g1
    write(r"stage3\candidate_A_peak_0.205.wav", y1)
    res["A_peak_norm_0.205"] = {"gainDb": round(20 * np.log10(g1), 2),
                                "rms_dbfs": round(20 * np.log10(np.sqrt(np.mean(y1 ** 2))), 2),
                                "peak": round(float(np.max(np.abs(y1))), 4),
                                "relBands": spec_rel(y1)}

    # 目标 2：中值 RMS = -16 dBFS（创作期常用试听电平），不做任何动态处理
    g2 = 10 ** (-16 / 20) / rms
    y2 = x0 * g2
    write(r"stage3\candidate_B_rms_-16.wav", y2)
    res["B_rms_norm_-16"] = {"gainDb": round(20 * np.log10(g2), 2),
                             "rms_dbfs": round(20 * np.log10(np.sqrt(np.mean(y2 ** 2))), 2),
                             "peak": round(float(np.max(np.abs(y2))), 4),
                             "peakDbfs": round(20 * np.log10(np.max(np.abs(y2))), 2),
                             "crestDb": round(20 * np.log10(np.max(np.abs(y2)) / np.sqrt(np.mean(y2 ** 2))), 2),
                             "relBands": spec_rel(y2)}

    # 目标 3：中值 RMS = -20 dBFS（安静试听）
    g3 = 10 ** (-20 / 20) / rms
    y3 = x0 * g3
    write(r"stage3\candidate_C_rms_-20.wav", y3)
    res["C_rms_norm_-20"] = {"gainDb": round(20 * np.log10(g3), 2),
                             "rms_dbfs": round(20 * np.log10(np.sqrt(np.mean(y3 ** 2))), 2),
                             "peak": round(float(np.max(np.abs(y3))), 4),
                             "relBands": spec_rel(y3)}
    res["relBandsOfSource"] = spec_rel(x0)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
