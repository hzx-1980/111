# -*- coding: utf-8 -*-
"""stage3/wav_audit.py — 阶段3 音频审计（只读 WAV，不修改任何文件）

纯 numpy + wave（scipy 未安装，遵守「不装包」）。
输出结构化 JSON，供 audio_diagnosis.md 引用。

用法:
  E:\\Python313\\python.exe stage3\\wav_audit.py "out\\面包会有的_steps40_short.wav" [--song src\\song.json] [--out stage3\\audit_xxx.json]

覆盖用户要求的每一项：
  5.1 采样率/声道/位深/时长/峰值/RMS/DC Offset/削波/静音区间/单帧能量包络/
      低频(20-200Hz 占比 + FFT 固定频峰 + DC 漂移)/高频(>8kHz 占比 + 尖峰 + 谱平坦度)/
      谐波结构(整数倍)/过零率
  5.2 连续性: 音符边界波形连续性、相邻样本跳变、静音段、相位/频率不连续、包络跳变
"""
import json
import sys
import wave

import numpy as np

SR = 44100
HOP = 512
FPS = SR / HOP  # 86.1328125


# --------------------------------------------------------------------------- 读
def read_wav(path):
    with wave.open(path, "rb") as w:
        nch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 4:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError("unsupported sampwidth %d" % sw)
    if nch > 1:
        x = x.reshape(-1, nch).mean(axis=1)
    return x, sr, nch, sw * 8


def r6(v, n=6):
    if v is None:
        return None
    if isinstance(v, (list, tuple)):
        return [r6(i, n) for i in v]
    if isinstance(v, (np.floating, float)):
        f = float(v)
        if not np.isfinite(f):
            return "nan/inf"
        return round(f, n)
    if isinstance(v, (np.integer,)):
        return int(v)
    return v


def db(v):
    return 20 * np.log10(max(v, 1e-12))


# --------------------------------------------------------------------------- 基础电平
def levels(x, sr):
    out = {}
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x ** 2)))
    out.update({
        "samples": int(len(x)), "durationSec": round(len(x) / sr, 4),
        "peak": round(peak, 6), "peakDbFS": round(db(peak), 2),
        "rms": round(rms, 6), "rmsDbFS": round(db(rms), 2),
        "crestDb": round(db(peak) - db(rms), 2),
        "dcOffset": round(float(np.mean(x)), 6),
        "dcDbFS_rel_peak": round(db(abs(float(np.mean(x))) / max(peak, 1e-12)), 2),
        "clipCount_ge_0999": int(np.sum(np.abs(x) >= 0.9990)),
        "clipCount_samples_at_1_0": int(np.sum(np.abs(x) >= 0.99997)),
        "nearClip_ge_095": int(np.sum(np.abs(x) >= 0.95)),
        "nearClip_ge_09": int(np.sum(np.abs(x) >= 0.90)),
    })
    # 削波「段」而不是样本点（连续的 >=0.999 视为一段）
    above = np.abs(x) >= 0.9990
    segs = []
    if above.any():
        d = np.diff(np.concatenate(([0], above.view(np.int8), [0])))
        st, en = np.where(d == 1)[0], np.where(d == -1)[0]
        segs = [{"startSec": round(a / sr, 5), "lenSamples": int(b - a)} for a, b in zip(st, en)]
    out["clipSegments"] = segs[:20]
    # RMS 均方根 vs 峰值的关系：RMS-5.4 是否由「准方波」造成？看 abs 的分布
    a = np.abs(x)
    out["absPercentiles"] = {str(p): round(float(np.percentile(a, p)), 5)
                             for p in (50, 90, 99, 99.5, 99.9, 100)}
    # 过零率（整体 + 分段）
    zc = np.count_nonzero(np.diff(np.signbit(x)))
    out["zcrOverall_perSec"] = round(zc / (len(x) / sr), 1)
    out["zcrExpected_for_261to392Hz_sine"] = round(2 * 300.0, 1)
    return out


# --------------------------------------------------------------------------- 20ms 帧
def frame_db(x, sr, win=0.02, hop=0.01):
    f = int(win * sr)
    h = int(hop * sr)
    k = max(0, (len(x) - f) // h + 1)
    e = np.array([np.sqrt(np.mean(x[i * h:i * h + f] ** 2)) for i in range(k)])
    t = (np.arange(k) * h + f / 2) / sr
    return t, e


# --------------------------------------------------------------------------- FFT
def spectrum(x, sr, nfft=None):
    nfft = nfft or 1 << int(np.ceil(np.log2(len(x))))
    w = np.hanning(len(x))
    X = np.fft.rfft(x * w, nfft)
    f = np.fft.rfftfreq(nfft, 1.0 / sr)
    mag = np.abs(X)
    return f, mag, nfft


def band_energy(f, mag, lo, hi):
    m = (f >= lo) & (f < hi)
    if not m.any():
        return 0.0, 0
    p = mag[m] ** 2
    return float(p.sum()), int(m.sum())


def band_report(x, sr):
    f, mag, nfft = spectrum(x, sr)
    p = mag ** 2
    total = float(p[1:].sum())
    bands = [(20, 60), (20, 200), (60, 200), (200, 1000), (1000, 4000),
             (4000, 8000), (8000, 16000), (16000, 22050)]
    out = {"spectrum_nfft": nfft, "totalPower": total, "bands": {}}
    for lo, hi in bands:
        e, _ = band_energy(f, mag, lo, hi)
        out["bands"][f"{lo}-{hi}Hz"] = {"energyPct": round(100 * e / max(total, 1e-30), 3),
                                        "db": round(10 * np.log10(max(e, 1e-30) / max(total, 1e-30)), 2)}
    dc = float(p[0])
    out["dcPowerPct"] = round(100 * dc / max(total + dc, 1e-30), 4)
    # 找最突出的固定频率峰（排除 20Hz 以下的超高斜率直流泄漏）
    order = np.argsort(p)[::-1]
    peaks = []
    seen = []
    for idx in order[:4000]:
        fr = f[idx]
        if fr < 20:
            continue
        if any(abs(fr - s) < 5 for s in seen):
            continue
        seen.append(fr)
        # 局部峰值检查
        if 0 < idx < len(p) - 1 and p[idx] >= p[idx - 1] and p[idx] >= p[idx + 1]:
            peaks.append({"hz": round(float(fr), 1), "relDb": round(10 * np.log10(max(p[idx], 1e-30) / max(p.max(), 1e-30)), 2)})
        if len(peaks) >= 25:
            break
    out["topSpectralPeaks"] = peaks
    # 低频区（20–300Hz）专找固定峰 —— 「轰鸣感」的直接证据
    lo_m = (f >= 20) & (f <= 300)
    if lo_m.any():
        sub_f, sub_p = f[lo_m], p[lo_m]
        k = int(np.argmax(sub_p))
        out["strongestLFPeakHz"] = round(float(sub_f[k]), 1)
        out["strongestLFPeak_relDb"] = round(10 * np.log10(max(sub_p[k], 1e-30) / max(sub_p.max(), 1e-30)), 2)
        out["strongestLFPeak_energyPctOfTotalAbove20Hz"] = round(100 * float(sub_p[k]) / max(total, 1e-30), 3)
    return out


def spectral_flatness(x, sr, frame=2048, hop=1024):
    """谱平坦度（0=纯音，1=白噪）。按帧算中位数。"""
    w = np.hanning(frame)
    vals = []
    lf = []
    for s in range(0, max(1, len(x) - frame), hop):
        seg = x[s:s + frame] * w
        if np.sqrt(np.mean(seg ** 2)) < 1e-4:
            continue
        P = np.abs(np.fft.rfft(seg)) ** 2 + 1e-20
        vals.append(float(np.exp(np.mean(np.log(P))) / np.mean(P)))
        # >8kHz 的平坦度
        f = np.fft.rfftfreq(frame, 1 / sr)
        m = f > 8000
        Ph = P[m]
        lf.append(float(np.exp(np.mean(np.log(Ph))) / np.mean(Ph)))
    return {"flatnessMedian": round(float(np.median(vals)), 5) if vals else None,
            "flatnessMean": round(float(np.mean(vals)), 5) if vals else None,
            "flatnessAbove8kMedian": round(float(np.median(lf)), 5) if lf else None,
            "flatnessFrames": len(vals)}


# --------------------------------------------------------------------------- F0 / 谐波
def f0_ac(x, sr, fmin=70.0, fmax=800.0, frame=4096, hop=512):
    """归一化自相关 F0（帧=hop 帧长 4096，hop=512 = 1 mel 帧）。"""
    n = len(x)
    w = np.hanning(frame)
    nfft = 1 << int(np.ceil(np.log2(2 * frame)))
    tmax = int(sr / fmin)
    tmin = int(sr / fmax)
    ts, f0s, confs = [], [], []
    for s in range(0, max(1, n - frame), hop):
        seg = x[s:s + frame] * w
        if np.sqrt(np.mean(seg ** 2)) < 1e-5:
            ts.append((s + frame / 2) / sr); f0s.append(0.0); confs.append(0.0); continue
        F = np.fft.rfft(seg, nfft)
        ac = np.fft.irfft(F * np.conj(F), nfft)
        ac = ac / (ac[0] + 1e-12)
        seg_ac = ac[tmin:tmax + 1]
        k = int(np.argmax(seg_ac))
        thr = 0.9 * seg_ac[k]
        kk = k
        for j in range(k + 1):
            if seg_ac[j] >= thr and j > 0 and seg_ac[j] >= seg_ac[j - 1] and seg_ac[j] >= seg_ac[min(j + 1, len(seg_ac) - 1)]:
                kk = j; break
        tau = tmin + kk
        a, b, c = ac[tau - 1], ac[tau], ac[tau + 1]
        den = a - 2 * b + c
        delta = 0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0
        ts.append((s + frame / 2) / sr)
        f0s.append(sr / (tau + delta) if tau + delta > 0 else 0.0)
        confs.append(float(seg_ac[kk]))
    return np.array(ts), np.array(f0s), np.array(confs)


def harmonicity(x, sr, f0hz, frame=4096, hop=2048):
    """谐波「整数倍」检验：在每帧谱上测
       - HNR（谐波能量 / 总能量，谐波位置用 f0 的整数倍 ±3% 带宽）
       - 非整数倍能量（噪声腿）占比
       - 低频处 1×f0 与 DC/低频包的对比
    """
    w = np.hanning(frame)
    f = np.fft.rfftfreq(frame, 1 / sr)
    hnr, noise_frac, h2_h1 = [], [], []
    for s in range(0, max(1, len(x) - frame), hop):
        seg = x[s:s + frame] * w
        if np.sqrt(np.mean(seg ** 2)) < 1e-3:
            continue
        P = np.abs(np.fft.rfft(seg)) ** 2
        Pm = (f > 40) & (f < 16000)
        tot = P[Pm].sum()
        if tot <= 0:
            continue
        mask = np.zeros_like(Pm)
        for h in range(1, int(16000 / f0hz) + 1):
            fc = h * f0hz
            if fc >= 16000:
                break
            bw = max(20.0, fc * 0.03)
            mask |= (f > fc - bw) & (f < fc + bw)
        hE = P[mask & Pm].sum()
        hnr.append(10 * np.log10(max(hE, 1e-30) / max(tot - hE, 1e-30)))
        noise_frac.append(1 - hE / tot)
    return {"hnrDbMedian": round(float(np.median(hnr)), 2) if hnr else None,
            "hnrDbMean": round(float(np.mean(hnr)), 2) if hnr else None,
            "nonHarmonicEnergyFracMedian": round(float(np.median(noise_frac)), 4) if noise_frac else None,
            "frames": len(hnr)}


# --------------------------------------------------------------------------- 连续性
def discontinuity(x, sr, notes=None):
    out = {}
    d = np.abs(np.diff(x))
    out["maxAbsDiff"] = round(float(d.max()), 6)
    out["maxAbsDiffSec"] = round(float(np.argmax(d)) / sr, 5)
    # 典型相邻样本差分（对比用）
    out["diffPercentiles"] = {str(p): round(float(np.percentile(d, p)), 6) for p in (50, 90, 99, 99.9, 100)}
    # 「跳变」阈值：正常歌声相邻样本差不会超过 2*peak*f/sr 的包络量级，
    # 这里用 p99.9 的 8 倍作为突变判定（保守），同时列出 top 事件
    thr = float(np.percentile(d, 99.9)) * 8
    idx = np.where(d > max(thr, 1e-4))[0]
    events = [{"sec": round(float(i) / sr, 5), "absDiff": round(float(d[i]), 6),
               "x[i]": round(float(x[i]), 6), "x[i+1]": round(float(x[i + 1]), 6)} for i in idx[:40]]
    out["jumpThreshold"] = round(thr, 6)
    out["jumpEvents"] = events
    out["jumpEventCount"] = int(len(idx))

    # 静音段（> -50 dBFS 以下视作近静音，按 10ms 帧）
    t, e = frame_db(x, sr, 0.01, 0.01)
    e_db = 20 * np.log10(np.maximum(e, 1e-12))
    quiet = e_db < -50
    segs = []
    if quiet.any():
        dd = np.diff(np.concatenate(([0], quiet.view(np.int8), [0])))
        st, en = np.where(dd == 1)[0], np.where(dd == -1)[0]
        segs = [{"startSec": round(float(t[a] - 0.005), 4), "durSec": round(float(t[b - 1] + 0.005 - (t[a] - 0.005)), 4)}
                for a, b in zip(st, en) if (b - a) >= 2]
    out["quietSegments_below_minus50dB"] = segs[:30]
    out["quietSegCount"] = len(segs)

    # 包络（20ms 帧），找能量突变
    t2, e2 = frame_db(x, sr, 0.02, 0.01)
    e_db2 = 20 * np.log10(np.maximum(e2, 1e-12))
    de = np.diff(e_db2)
    out["envelopeStepDb"] = {
        "maxRiseDbPer10ms": round(float(np.max(de)), 2) if len(de) else None,
        "maxFallDbPer10ms": round(float(np.min(de)), 2) if len(de) else None,
        "atRiseSec": round(float(t2[int(np.argmax(de)) + 1]), 4) if len(de) else None,
        "atFallSec": round(float(t2[int(np.argmin(de)) + 1]), 4) if len(de) else None,
    }
    # 包络整体轮廓（每 100ms 一个采样点，便于肉眼比对音符边界）
    step = max(1, int(0.05 / 0.01))
    out["envelope_50ms"] = [{"sec": round(float(t2[i]), 3), "dbfs": round(float(e_db2[i]), 1)}
                            for i in range(0, len(t2), step)]

    # 音符边界专门检查
    if notes:
        edges = []
        for i, n in enumerate(notes):
            edges.append(("start", n["t0"], i + 1))
            edges.append(("end", n["t0"] + n["dur"], i + 1))
        edge_info = []
        for kind, tt, ni in edges:
            c = int(round(tt * sr))
            lo, hi = max(0, c - int(0.05 * sr)), min(len(x), c + int(0.05 * sr))
            if hi - lo < 10:
                continue
            seg = x[lo:hi]
            dseg = np.abs(np.diff(seg))
            # 该点附近的滑音/跳变估计：过零点间距随时间
            zc = np.where(np.diff(np.signbit(seg)))[0] + 1
            edge_info.append({
                "kind": kind, "note": ni, "atSec": round(tt, 4),
                "meanAbsAmp_50ms": round(float(np.mean(np.abs(seg))), 6),
                "meanAbsAmp_before20ms": round(float(np.mean(np.abs(x[max(0, c - int(0.02 * sr)):c]))), 6) if c > 0 else None,
                "meanAbsAmp_after20ms": round(float(np.mean(np.abs(x[c:min(len(x), c + int(0.02 * sr))]))), 6),
                "maxAbsDiff_in_50ms": round(float(dseg.max()), 6),
                "zeroCrossings_in_50ms": int(len(zc)),
                "zcrHz_est": round(float(len(zc) / (min(len(x), c + int(0.05*sr)) - lo) * sr / 2), 1),
            })
        out["noteEdges"] = edge_info
    return out


def phase_continuity(x, sr, notes):
    """在音符边界附近逐周期估计「瞬时频率」，看是否突变；以及相位是否连续。
    做法：对 20ms 滑窗做 Hilbert 近似（FFT 解析信号）取瞬时相位，看相位增量是否跳。"""
    res = []
    win = 1024
    hop = 128
    w = np.hanning(win)
    n = len(x)
    nfft = 1 << int(np.ceil(np.log2(2 * win)))
    ifph = []
    for s in range(0, max(1, n - win), hop):
        seg = x[s:s + win] * w
        X = np.fft.fft(seg, nfft)
        h = np.zeros(nfft); h[0] = 1; h[1:nfft // 2] = 2; h[nfft // 2] = 1
        an = np.fft.ifft(X * h)[:win]
        ph = np.unwrap(np.angle(an))
        mid = win // 2
        # 瞬时频率 = dphi/dt / 2pi
        ifr = (ph[mid + 1] - ph[mid - 1]) / 2 * sr / (2 * np.pi) if mid + 1 < win else 0.0
        ifph.append(((s + mid) / sr, float(ifr)))
    arr = np.array(ifph)
    for i, nt in enumerate(notes):
        a = nt["t0"]; b = a + nt["dur"]
        m = (arr[:, 0] > a + 0.02) & (arr[:, 0] < b - 0.02)
        seg = arr[m, 1]
        seg = seg[(seg > 50) & (seg < 2000)]
        res.append({"note": i + 1, "ifrMedianHz": round(float(np.median(seg)), 1) if len(seg) else None,
                    "ifrP05": round(float(np.percentile(seg, 5)), 1) if len(seg) else None,
                    "ifrP95": round(float(np.percentile(seg, 95)), 1) if len(seg) else None,
                    "ifrMad": round(float(np.median(np.abs(seg - np.median(seg)))), 1) if len(seg) else None})
    # 边界 100ms 内的瞬时频率轨迹（每个 5ms 一个点）
    traces = []
    for i, nt in enumerate(notes):
        c = nt["t0"]
        if c <= 0:
            continue
        m = (arr[:, 0] > c - 0.05) & (arr[:, 0] < c + 0.05)
        traces.append({"note": i + 1, "boundarySec": round(c, 4),
                       "ifrTrace": [[round(float(a), 4), round(float(b), 1)] for a, b in arr[m]]})
    return {"perNoteInstantFreq": res, "boundaryTraces": traces}


# --------------------------------------------------------------------------- 主
def main(argv):
    path = argv[1]
    song = None
    out_path = None
    if "--song" in argv:
        with open(argv[argv.index("--song") + 1], encoding="utf-8") as f:
            song = json.load(f)
    if "--out" in argv:
        out_path = argv[argv.index("--out") + 1]
    x, sr, nch, bits = read_wav(path)
    notes = song["tracks"][0]["notes"] if song else None

    res = {"file": path, "sampleRate": sr, "channels": nch, "bitDepth": bits}
    res["levels"] = levels(x, sr)
    res["spectrum"] = band_report(x, sr)
    res["spectralFlatness"] = spectral_flatness(x, sr)

    ts, f0s, conf = f0_ac(x, sr)
    vo = (f0s > 0) & (conf >= 0.5)
    res["f0"] = {"frameSec": round(4096 / sr * 1000, 1), "frames": int(len(f0s)),
                 "voicedFrames": int(vo.sum()), "voicedRatio": round(float(vo.mean()), 4),
                 "medianHz": round(float(np.median(f0s[vo])), 2) if vo.any() else None,
                 "lowConfFrames": int(((f0s > 0) & (conf < 0.5)).sum()),
                 "jumpFrames_gt60Hz": int(np.sum(np.abs(np.diff(np.where(vo, f0s, 0))) > 60))}
    # 逐 50ms 的 f0（给报告画表用）
    if vo.any():
        res["f0"]["medianHzPerNote"] = []
        if notes:
            for i, nt in enumerate(notes):
                a, b = nt["t0"], nt["t0"] + nt["dur"]
                m = (ts >= a) & (ts <= b) & vo
                res["f0"]["medianHzPerNote"].append({
                    "note": i + 1, "targetHz": round(440 * 2 ** ((nt["midi"] - 69) / 12), 2),
                    "measuredHz": round(float(np.median(f0s[m])), 2) if m.any() else None,
                    "voicedFramesInNote": int(m.sum()),
                    "noteFrames": int(((ts >= a) & (ts <= b)).sum())})
        # 全局谐波性用中位 f0
        hz = float(np.median(f0s[vo]))
        res["harmonicity"] = harmonicity(x, sr, hz)
        res["harmonicity"]["f0UsedHz"] = round(hz, 2)
        # 每帧 HNR（10 帧步长），看哪些段噪声大
        w = np.hanning(2048)
        f = np.fft.rfftfreq(2048, 1 / sr)
        rollout = []
        for s in range(0, max(1, len(x) - 2048), 2048):
            seg = x[s:s + 2048] * w
            e = np.sqrt(np.mean(seg ** 2))
            if e < 1e-3:
                rollout.append([round(s / sr, 3), None]); continue
            P = np.abs(np.fft.rfft(seg)) ** 2
            mask = np.zeros(len(P), bool)
            for h in range(1, int(16000 / hz) + 1):
                fc = h * hz
                if fc >= 16000: break
                bw = max(20.0, fc * 0.03)
                mask |= (f > fc - bw) & (f < fc + bw)
            Pm = (f > 40) & (f < 16000)
            hE = P[mask & Pm].sum(); T = P[Pm].sum()
            rollout.append([round(s / sr, 3), round(float(10 * np.log10(max(hE, 1e-30) / max(T - hE, 1e-30))), 1)])
        res["harmonicity"]["hnrRollout46ms"] = rollout

    res["continuity"] = discontinuity(x, sr, notes)
    if notes:
        res["phase"] = phase_continuity(x, sr, notes)

    s = json.dumps(res, ensure_ascii=False, indent=1, default=r6)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(s)
        print("written", out_path, len(s), "bytes")
    else:
        print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
