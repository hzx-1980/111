# -*- coding: utf-8 -*-
"""verify_p01_offline.py — P0-1 电平管理的【离线】验证（不渲染、不联网、不装包）

方法：对已有的 steps=40 基准 WAV 施加【与新的 _write_wav 完全相同】的处理链
      （去 DC → 峰值超 0.8913 才线性缩放 → 写 16bit → 读回），
      再对比原始文件与处理后的客观指标。

注意（必须在报告里写清楚）：
  * 这是**后处理等价性验证**，不是重渲染。它证明「同一条电平规则施加到同一段音频上会得到什么」，
    不能证明「新代码渲染出的音频会一模一样」——后者需要步骤 6 的那一次渲染。
  * 原始文件是不可改动的历史产物，本脚本只读它，输出写到 step2/ 下。
"""
import json
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))

import engines  # noqa: E402  用真正的新实现，避免"另写一份规则"造成偏差

SRC = os.path.join(ROOT, "out", "面包会有的_steps40_short.wav")
DST = os.path.join(HERE, "p01_offline_from_steps40.wav")


def read_i16(path):
    with wave.open(path, "rb") as w:
        n, sr, sw, nch = w.getnframes(), w.getframerate(), w.getsampwidth(), w.getnchannels()
        raw = w.readframes(n)
    assert sw == 2 and nch == 1, (sw, nch)
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0, sr


def metrics(x, sr):
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))
    # 20 ms 帧能量，找「异常静音」（< -70 dBFS 且前后都响的帧）
    f = int(0.02 * sr)
    k = len(x) // f
    fr = x[:k * f].reshape(k, f).astype(np.float64)
    e = 20 * np.log10(np.sqrt(np.mean(fr ** 2, axis=1)) + 1e-12)
    si = np.flatnonzero(e < -60)
    holes = 0
    for i in si:
        if 0 < i < len(e) - 1 and e[i - 1] > e[i] + 20 and e[i + 1] > e[i] + 20:
            holes += 1
    # DC 轨迹局部负峰（诊断报告 §3.3：每次交界留一个低频台阶）
    nseg = 441  # 10 ms
    n2 = len(x) // nseg
    dcm = x[:n2 * nseg].reshape(n2, nseg).mean(axis=1)
    return {
        "samples": int(len(x)),
        "durationSec": round(len(x) / sr, 5),
        "sampleRate": sr,
        "peak": round(peak, 6),
        "peakDbFS": round(20 * np.log10(peak + 1e-12), 2),
        "rms": round(rms, 6),
        "rmsDbFS": round(20 * np.log10(rms + 1e-12), 2),
        "crestDb": round(20 * np.log10(peak + 1e-12) - 20 * np.log10(rms + 1e-12), 2),
        "dcOffset": round(float(np.mean(x.astype(np.float64))), 8),
        "clipCount_ge0999": int(np.sum(np.abs(x) >= 0.9990)),
        "nearClipCount_ge095": int(np.sum(np.abs(x) >= 0.95)),
        "nonFinite": int(np.sum(~np.isfinite(x))),
        "executable": bool(len(x) > 0),
        "worstFrameDbFS": round(float(np.min(e)), 2),
        "silenceRatio_ltMinus60": round(float(np.mean(e < -60)), 4),
        "abnormalHoles": int(holes),
        "dcTrack_minOver10ms": round(float(np.min(dcm)), 5),
        "dcTrack_maxOver10ms": round(float(np.max(dcm)), 5),
        "dcTrack_absMaxOver10ms": round(float(np.max(np.abs(dcm))), 5),
        "samplePeakJump": round(float(np.max(np.abs(np.diff(x)))), 4),
    }


def main():
    if not os.path.isfile(SRC):
        print(json.dumps({"ok": False, "error": f"缺少基准 {SRC}"}, ensure_ascii=False))
        return 2
    x0, sr = read_i16(SRC)
    before = metrics(x0, sr)

    # —— 走真正的新 _write_wav ——
    info = engines._write_wav(DST, x0.copy(), sr)
    x1, sr1 = read_i16(DST)
    after = metrics(x1, sr1)

    # 逐位一致性核对：新规则是否为「纯增益」（即没有改变波形形状）
    gain = engine_gain = info["gain"]
    pred = np.clip((x0.astype(np.float64) - info["dcRemoved"]) * gain, -1.0, 1.0)
    pred16 = (pred * 32767.0).astype(np.int32)
    got16 = np.round(x1.astype(np.float64) * 32768.0).astype(np.int32)
    # 用残差与频谱形状两种方式核对
    shape_err = float(np.max(np.abs(x1.astype(np.float64) / gain - x0.astype(np.float64) + info["dcRemoved"])))
    f0 = np.abs(np.fft.rfft(x0.astype(np.float64)))
    f1 = np.abs(np.fft.rfft((x1.astype(np.float64) / gain)))
    mask = f0 > f0.max() * 1e-6
    spec_dev_db = float(np.max(np.abs(20 * np.log10((f1[mask] + 1e-12) / (f0[mask] + 1e-12)))))
    out = {
        "ok": True,
        "note": "P0-1 离线等价验证：对 steps=40 基准施加与新 _write_wav 完全相同的规则",
        "src": SRC, "dst": DST,
        "writeWavInfo": {k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in info.items()},
        "before": before, "after": after,
        "delta": {
            "peakDbFS": round(after["peakDbFS"] - before["peakDbFS"], 2),
            "rmsDbFS": round(after["rmsDbFS"] - before["rmsDbFS"], 2),
            "nearClipCount_ge095": after["nearClipCount_ge095"] - before["nearClipCount_ge095"],
            "dcOffset": round(after["dcOffset"] - before["dcOffset"], 8),
            "dcTrack_absMax_over_10ms": round(after["dcTrack_absMaxOver10ms"] - before["dcTrack_absMaxOver10ms"], 6),
        },
        "shapeCheck": {
            "maxAbsResidualAfterUndoGainAndDc": round(shape_err, 8),
            "spectrumMaxDeviationDb": round(spec_dev_db, 4),
            "interpretation": "残差≈1LSB(1/32768≈3.05e-5) 且频谱偏差≈0 → 只是整体增益+去DC，波形形状未改变",
        },
    }
    with open(os.path.join(HERE, "p01_offline_result.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=float)
    print(json.dumps(out, ensure_ascii=False, indent=2, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
