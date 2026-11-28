# -*- coding: utf-8 -*-
"""audio_metrics.py — WAV 客观指标（只读音频文件，不做任何主观评价）

指标：
  duration, sampleRate, channels, bitDepth
  peak, rms_db, crest_db, clip_count(>=0.9990), silence_ratio
  DC offset, 首尾是否有突发
  逐音符 F0：用 YIN 估计，取每个音符中段 60% 的帧中位数，换算为 vs 目标 MIDI 的 cents 偏差
用法:
  python audio_metrics.py file.wav [--song song.json]
"""
import json
import sys
import wave

import numpy as np


def read_wav(path):
    with wave.open(path, "rb") as w:
        nch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 4:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    elif sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        x = v.astype(np.float64) / 8388608.0
    else:
        raise ValueError(f"unsupported sampwidth {sw}")
    if nch > 1:
        x = x.reshape(-1, nch).mean(axis=1)
    return x, sr, nch, sw * 8


def yin_f0(x, sr, fmin=70.0, fmax=800.0, frame=2048, hop=256, thr=0.12):
    """YIN 差分函数法（纯 numpy），返回 (times, f0_hz)，f0=0 表示未检出。"""
    n = len(x)
    if n < frame + 2:
        return np.array([]), np.array([])
    tmax = int(sr / fmin)
    tmin = int(sr / fmax)
    width = frame
    w = np.hanning(frame)
    times, f0s = [], []
    for start in range(0, n - frame - tmax, hop):
        seg = x[start:start + frame] * w
        e0 = np.sum(seg * seg)
        # 纯 numpy 差分函数 d(tau) = sum_{j<W} (x[j]-x[j+tau])^2
        df = np.zeros(tmax + 1)
        buf = x[start:start + frame + tmax]
        maxt = min(tmax, len(buf) - frame)
        for tau in range(1, maxt + 1):
            d2 = buf[:frame] - buf[tau:tau + frame]
            df[tau] = float(np.sum(d2 * d2))
        if maxt < tmax:
            df[maxt + 1:] = e0 + np.sum(buf[:frame] ** 2)
        cs = np.cumsum(df)
        cm = np.ones_like(df)
        nz = cs > 1e-12
        cm[nz] = df[nz] * np.arange(len(df))[nz] / cs[nz]
        found = None
        for t in range(tmin, min(tmax, len(cm) - 2)):
            if cm[t] < thr:
                while t + 2 < len(cm) and cm[t + 1] < cm[t]:
                    t += 1
                a, b, c = cm[t - 1], cm[t], cm[t + 1]
                den = (a - 2 * b + c)
                delta = 0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0
                found = t + delta
                break
        times.append((start + frame / 2) / sr)
        f0s.append(sr / found if found and found > 0 else 0.0)
    return np.array(times), np.array(f0s)


def cents(f, ref):
    if f <= 0 or ref <= 0:
        return None
    return 1200.0 * np.log2(f / ref)


def _ac_norm(x, sr, fmin=70.0, fmax=800.0, frame=2048, hop=256):
    """归一化自相关法（CPU 便宜、对谐波噪声稳健），返回 (times, f0, conf)。"""
    tmax = int(sr / fmin)
    tmin = int(sr / fmax)
    n = len(x)
    w = np.hanning(frame)
    nfft = 1 << int(np.ceil(np.log2(2 * frame)))
    times, f0s, confs = [], [], []
    for start in range(0, max(0, n - frame), hop):
        seg = x[start:start + frame] * w
        e = np.sqrt(np.sum(seg * seg))
        if e < 1e-5:
            times.append((start + frame / 2) / sr)
            f0s.append(0.0)
            confs.append(0.0)
            continue
        f = np.fft.rfft(seg, nfft)
        ac = np.fft.irfft(f * np.conj(f), nfft)
        ac = ac / (ac[0] + 1e-12)
        seg_ac = ac[tmin:tmax + 1]
        if len(seg_ac) == 0:
            times.append((start + frame / 2) / sr)
            f0s.append(0.0)
            confs.append(0.0)
            continue
        k = int(np.argmax(seg_ac))
        # 取第一个达到最大值 90% 的峰（避免倍频错误）
        thr = 0.9 * seg_ac[k]
        kk = k
        for j in range(k + 1):
            if seg_ac[j] >= thr and j > 0 and seg_ac[j] >= seg_ac[j - 1] and seg_ac[j] >= seg_ac[min(j + 1, len(seg_ac) - 1)]:
                kk = j
                break
        tau = tmin + kk
        if 0 < tau < nfft - 1 and tau - tmin > 0:
            a, b, c = ac[tau - 1], ac[tau], ac[tau + 1]
            den = a - 2 * b + c
            delta = 0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0
        else:
            delta = 0.0
        times.append((start + frame / 2) / sr)
        f0s.append(sr / (tau + delta) if tau + delta > 0 else 0.0)
        confs.append(float(seg_ac[kk]))
    return np.array(times), np.array(f0s), np.array(confs)


def analyze(path, song=None, seg_frac=(0.2, 0.8)):
    x, sr, nch, bits = read_wav(path)
    res = {"file": path, "sampleRate": sr, "channels": nch, "bitDepth": bits,
           "samples": int(len(x))}
    res["durationSec"] = round(len(x) / sr, 4)
    if len(x) == 0:
        res["error"] = "空音频"
        return res
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    res["peak"] = round(peak, 6)
    res["peakDbFS"] = round(20 * np.log10(peak + 1e-12), 2)
    res["rms"] = round(rms, 6)
    res["rmsDbFS"] = round(20 * np.log10(rms + 1e-12), 2)
    res["crestDb"] = round(res["peakDbFS"] - res["rmsDbFS"], 2)
    res["clipCount"] = int(np.sum(np.abs(x) >= 0.9990))
    res["nearClipCount"] = int(np.sum(np.abs(x) >= 0.95))
    res["clipping"] = bool(res["clipCount"] > 0)
    res["dcOffset"] = round(float(np.mean(x)), 6)
    # 静音比例（-60 dBFS 以下按 20ms 帧计）
    f = int(0.02 * sr)
    k = len(x) // f
    if k:
        fr = x[:k * f].reshape(k, f)
        e = 20 * np.log10(np.sqrt(np.mean(fr ** 2, axis=1)) + 1e-12)
        res["silenceRatio"] = round(float(np.mean(e < -60)), 4)
        res["framesBelowMinus60dB"] = int(np.sum(e < -60))
    # 起止
    nz = np.nonzero(np.abs(x) > 1e-4)[0]
    if len(nz):
        res["firstSoundSec"] = round(nz[0] / sr, 4)
        res["lastSoundSec"] = round(nz[-1] / sr, 4)

    # F0：YIN（更准但慢）与归一化自相关（快、对谐波噪声稳健）都算，交叉核对
    t, f0 = yin_f0(x, sr)
    t2, f0b, conf = _ac_norm(x, sr)
    m = (f0b > 0)
    f0_use = f0b.copy()
    f0_use[conf < 0.5] = 0.0  # 低置信度帧不计为浊音
    voiced = f0_use[f0_use > 0]
    res["f0"] = {"method": "ac_norm (primary) + yin (cross-check)",
                 "frames": int(len(f0b)), "voicedFrames": int(len(voiced)),
                 "voicedRatio": round(float(len(voiced) / max(1, len(f0b))), 3),
                 "medianHz": round(float(np.median(voiced)), 2) if len(voiced) else None,
                 "p05Hz": round(float(np.percentile(voiced, 5)), 2) if len(voiced) else None,
                 "p95Hz": round(float(np.percentile(voiced, 95)), 2) if len(voiced) else None}
    res["f0"]["jumpFrames"] = int(np.sum(np.abs(np.diff(f0_use)) > 60)) if len(f0_use) > 1 else 0
    res["f0"]["lowConfFrames"] = int(np.sum((f0b > 0) & (conf < 0.5)))

    if song:
        per = []
        for ti, tr in enumerate(song.get("tracks", [])):
            for ni, n in enumerate(tr.get("notes", [])):
                a = n["t0"] + n["dur"] * seg_frac[0]
                b = n["t0"] + n["dur"] * seg_frac[1]
                m = (t2 >= a) & (t2 <= b) & (f0b > 0) & (conf >= 0.5)
                my = (t >= a) & (t <= b) & (f0 > 0)
                ref = 440.0 * 2 ** ((n["midi"] - 69) / 12.0)
                seg = f0b[m]
                item = {"note": ni + 1, "lyric": n.get("lyric"), "midi": n["midi"],
                        "targetHz": round(ref, 2), "win": [round(a, 3), round(b, 3)],
                        "voicedFrames": int(len(seg))}
                if len(seg):
                    med = float(np.median(seg))
                    item["measuredHz"] = round(med, 2)
                    item["cents"] = round(float(cents(med, ref)), 1)
                    item["absCents"] = round(abs(item["cents"]), 1)
                    item["centsIqr"] = round(float(np.percentile(seg, 75) - np.percentile(seg, 25)) * 1200
                                             / np.log(2) / med, 1)
                    if my.any():
                        medy = float(np.median(f0[my]))
                        item["yinHz"] = round(medy, 2)
                        item["yinCents"] = round(float(cents(medy, ref)), 1)
                    item["present"] = True
                else:
                    item["present"] = False
                per.append(item)
        res["perNote"] = per
        got = [p for p in per if p.get("present")]
        if got:
            res["pitch"] = {
                "notesMeasured": len(got), "notesTotal": len(per),
                "medianAbsCents": round(float(np.median([p["absCents"] for p in got])), 1),
                "maxAbsCents": round(float(max(p["absCents"] for p in got)), 1),
                "p95AbsCents": round(float(np.percentile([p["absCents"] for p in got], 95)), 1),
                "within25cents": int(sum(1 for p in got if p["absCents"] < 25)),
                "within50cents": int(sum(1 for p in got if p["absCents"] < 50)),
            }
    return res


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    song = None
    if "--song" in argv:
        with open(argv[argv.index("--song") + 1], encoding="utf-8") as f:
            song = json.load(f)
    r = analyze(argv[1], song)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
