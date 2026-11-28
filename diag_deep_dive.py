# -*- coding: utf-8 -*-
"""stage3/deep_dive.py — 阶段3 定向取证（只读 WAV）

补齐 wav_audit.py 因为「泛化指标用错了假设」而测不准的项：
  1. 逐 mel 帧 F0（帧长 = 512 hop，不在音符内跨边界），算每帧 cents 偏差 → 判断「音符内部」是否割裂
  2. 逐 mel 帧 RMS + 谱质心 + 4–8k 占比 + FFT 局部 2 次谐波/基频比 → 判断是否在音高平台「漂移」
  3. 非谐波能量（残差谱）落在哪些频段 → 判断「轰鸣」的来源是低频还是宽带
  4. 20–200Hz 的低频包络 vs 整体包络 → 判断低频是「持续」还是「跟着音符跳」
  5. 波形统计：|x| 分布是否被压扁（削波重建 / 软饱和）
  6. 相邻 mel 帧谱相关系数 / 相邻帧幅度跳变 → 判断帧间不连续
"""
import json
import sys
import wave

import numpy as np

SR = 44100
HOP = 512


def read_wav(path):
    with wave.open(path, "rb") as w:
        nch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    return x, sr


def frame_f0(x, sr, win=1024, pad=1024):
    """逐 hop 帧 F0：取以该帧为中心、长度 1.5*hop 的窗（比 512 长，保证至少 2 个周期）。
    窗比 mel 帧稍宽是必要折中：392Hz 周期 112 样本，512 样本窗刚好 4.5 个周期。"""
    n = len(x)
    res = []
    nfft = 1 << int(np.ceil(np.log2(max(win, pad * 4))))
    w = np.hanning(win)
    fmin, fmax = 60.0, 1200.0
    tmin, tmax = int(sr / fmax), int(sr / fmin)
    for i in range(0, n // HOP):
        c = i * HOP + HOP // 2
        a = c - win // 2
        seg = np.zeros(win)
        src_a, src_b = max(0, a), min(n, a + win)
        seg[src_a - a:src_b - a] = x[src_a:src_b]
        seg *= w
        if np.sqrt(np.mean(seg ** 2)) < 1e-4:
            res.append((i * HOP / sr, 0.0, 0.0, 0.0, 0.0))
            continue
        F = np.fft.rfft(seg, nfft)
        ac = np.fft.irfft(F * np.conj(F), nfft)
        ac = ac / (ac[0] + 1e-12)
        s = ac[tmin:tmax + 1]
        k = int(np.argmax(s))
        thr = 0.9 * s[k]
        kk = k
        for j in range(k + 1):
            if s[j] >= thr and j > 0 and s[j] >= s[j - 1] and s[j] >= s[min(j + 1, len(s) - 1)]:
                kk = j
                break
        tau = tmin + kk
        aa, bb, cc = ac[tau - 1], ac[tau], ac[tau + 1]
        den = aa - 2 * bb + cc
        delta = 0.5 * (aa - cc) / den if abs(den) > 1e-12 else 0.0
        res.append((i * HOP / sr, sr / (tau + delta), float(s[kk]), 0.0, 0.0))
    return res


def frame_spectral_features(x, sr, win=2048):
    """逐 mel 帧（win 2048 = 4 帧，居中）的谱特征，hop=512。"""
    n = len(x)
    f = np.fft.rfftfreq(win, 1 / sr)
    rows = []
    w = np.hanning(win)
    for i in range(0, n // HOP):
        c = i * HOP + HOP // 2
        a = c - win // 2
        src_a, src_b = max(0, a), min(n, a + win)
        seg = np.zeros(win)
        seg[src_a - a:src_b - a] = x[src_a:src_b]
        seg *= w
        rms = float(np.sqrt(np.mean(seg ** 2)))
        P = np.abs(np.fft.rfft(seg)) ** 2
        tot = P[(f > 40)].sum() + 1e-30
        cent = float((f * P).sum() / (P.sum() + 1e-30))
        hi4 = P[(f >= 4000) & (f < 8000)].sum()
        hi8 = P[f >= 8000].sum()
        lo200 = P[(f >= 20) & (f < 200)].sum()
        # 局部谐波比：在 f0 整数倍处求和 / 总功率，用「局部频谱」而不是全局
        rows.append({"t": round(i * HOP / sr, 4), "rms": rms, "centroid": cent,
                     "hi4kPct": round(100 * hi4 / tot, 2),
                     "hi8kPct": round(100 * hi8 / tot, 2),
                     "lo200Pct": round(100 * lo200 / tot, 3),
                     "P": P if False else None})
    return rows, f


def harmonic_profile(x, sr, f0_track, win=4096):
    """每个 f0 帧：把频谱按 f0 折叠到「一个周期」的谐波位置，统计
       - 每个谐波的幅度（相对 H1）
       - 谐波之间（也就是「非整数倍」位置）的能量，按频段拆分
       → 判断：非谐波能量是低频轰鸣、中频粗糙，还是高频嘶声。
    """
    n = len(x)
    w = np.hanning(win)
    f = np.fft.rfftfreq(win, 1 / sr)
    out = []
    for (t, f0, conf, _, _) in f0_track:
        if f0 <= 0 or conf < 0.5:
            continue
        c = int(t * sr)
        a = c - win // 2
        seg = np.zeros(win)
        sa, sb = max(0, a), min(n, a + win)
        seg[sa - a:sb - a] = x[sa:sb]
        seg *= w
        P = np.abs(np.fft.rfft(seg)) ** 2
        Pm = (f > 40) & (f < 16000)
        tot = P[Pm].sum() + 1e-30
        hpos = np.zeros(len(P), bool)
        amps = []
        for h in range(1, int(16000 / f0) + 1):
            fc = h * f0
            if fc >= 16000:
                break
            bw = max(15.0, fc * 0.02)
            m = (f > fc - bw) & (f < fc + bw)
            hpos |= m
            amps.append(float(P[m].sum()))
        resid = Pm & ~hpos
        hA = P[hpos & Pm].sum()
        rA = P[resid].sum()
        rr = []
        for lo, hi in [(40, 200), (200, 800), (800, 2000), (2000, 4000), (4000, 8000), (8000, 16000)]:
            m = resid & (f >= lo) & (f < hi)
            rr.append(round(100 * P[m].sum() / (rA + 1e-30), 1))
        out.append({"t": round(t, 3), "f0": round(f0, 1),
                    "hnrDb": round(10 * np.log10(max(hA, 1e-30) / max(rA, 1e-30)), 1),
                    "residualPctOfTotal": round(100 * rA / tot, 1),
                    "residualByBandPct": dict(zip(["40-200", "200-800", "800-2k", "2k-4k", "4k-8k", "8k-16k"], rr)),
                    "h1_dB": round(10 * np.log10(max(amps[0], 1e-30) / max(tot, 1e-30)), 1),
                    "h2minusH1_dB": (round(10 * np.log10(max(amps[1], 1e-30) / max(amps[0], 1e-30)), 1)
                                     if len(amps) > 1 else None),
                    "h5plusPct": round(100 * sum(amps[4:]) / (sum(amps) + 1e-30), 1)})
    return out


def lowband_envelope(x, sr, band=(20, 200), win=2048):
    """低通（FFT 零相位）后逐帧 RMS，和整体 RMS 对比。"""
    nfft = 1 << int(np.ceil(np.log2(len(x))))
    X = np.fft.rfft(x, nfft)
    f = np.fft.rfftfreq(nfft, 1 / sr)
    mask = (f >= band[0]) & (f <= band[1])
    Xl = np.zeros_like(X)
    Xl[mask] = X[mask]
    lo = np.fft.irfft(Xl, nfft)[:len(x)]
    rows = []
    for i in range(0, len(x) // HOP):
        a = i * HOP
        b = min(len(x), a + HOP * 4)
        r_full = np.sqrt(np.mean(x[a:b] ** 2))
        r_lo = np.sqrt(np.mean(lo[a:b] ** 2))
        rows.append({"t": round(i * HOP / sr, 3),
                     "fullDb": round(20 * np.log10(max(r_full, 1e-12)), 1),
                     "loDb": round(20 * np.log10(max(r_lo, 1e-12)), 1)})
    return rows


def dc_track(x, sr, win=2048):
    rows = []
    for i in range(0, len(x) // HOP):
        a = i * HOP
        b = min(len(x), a + win)
        rows.append({"t": round(i * HOP / sr, 3), "dc": round(float(np.mean(x[a:b])), 5)})
    return rows


def amp_hist(x):
    a = np.abs(x)
    h, edges = np.histogram(a, bins=40, range=(0, 1.0))
    return {f"{edges[i]:.2f}-{edges[i+1]:.2f}": int(h[i]) for i in range(len(h)) if h[i]}


def main(argv):
    path = argv[1]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    song = None
    if "--song" in argv:
        with open(argv[argv.index("--song") + 1], encoding="utf-8") as f:
            song = json.load(f)
    x, sr = read_wav(path)
    notes = song["tracks"][0]["notes"] if song else []

    f0t = frame_f0(x, sr)
    spec, ff = frame_spectral_features(x, sr, win=2048)

    res = {"file": path}
    # 1) 逐帧 F0 + cents
    perframes = []
    for (t, f0, conf, _, _) in f0t:
        note = None
        for i, nt in enumerate(notes):
            if nt["t0"] <= t < nt["t0"] + nt["dur"]:
                note = (i + 1, nt["midi"])
        row = {"t": round(t, 4), "f0": round(f0, 2), "conf": round(conf, 3)}
        if note:
            ref = 440 * 2 ** ((note[1] - 69) / 12)
            row["note"] = note[0]
            row["cents"] = round(1200 * np.log2(f0 / ref), 1) if f0 > 0 else None
        perframes.append(row)
    res["perFrameF0"] = perframes
    # 每音符内部：cents 的 P5/P50/P95/MAD + 「音符内部出现 >50cents 的帧数」
    note_stats = []
    for i, nt in enumerate(notes):
        rows = [r for r in perframes if r.get("note") == i + 1 and r.get("cents") is not None]
        c = np.array([r["cents"] for r in rows])
        note_stats.append({
            "note": i + 1, "frames": len(rows),
            "centsP05": round(float(np.percentile(c, 5)), 1) if len(c) else None,
            "centsP50": round(float(np.percentile(c, 50)), 1) if len(c) else None,
            "centsP95": round(float(np.percentile(c, 95)), 1) if len(c) else None,
            "centsMAD": round(float(np.median(np.abs(c - np.median(c)))), 1) if len(c) else None,
            "framesOver50c": int(np.sum(np.abs(c) > 50)) if len(c) else None,
            "framesOver25c": int(np.sum(np.abs(c) > 25)) if len(c) else None,
        })
    res["perNotePitchInternal"] = note_stats

    # 2) 逐帧谱特征（只保留 1 位小数，体积可控）
    res["perFrameSpectral"] = [{"t": r["t"], "rmsDb": round(20 * np.log10(max(r["rms"], 1e-9)), 1),
                                "centroid": round(r["centroid"], 1),
                                "hi4kPct": r["hi4kPct"], "hi8kPct": r["hi8kPct"],
                                "lo200Pct": r["lo200Pct"]} for r in spec]
    # 分段汇总（每音符）
    for i, nt in enumerate(notes):
        rows = [r for r in spec if nt["t0"] <= r["t"] < nt["t0"] + nt["dur"]]
        if not rows:
            continue
        note_stats[i]["centroidMin"] = round(min(r["centroid"] for r in rows), 1)
        note_stats[i]["centroidMax"] = round(max(r["centroid"] for r in rows), 1)
        note_stats[i]["hi4kPctMedian"] = round(float(np.median([r["hi4kPct"] for r in rows])), 2)
        note_stats[i]["rmsDbMedian"] = round(float(np.median([20 * np.log10(max(r["rms"], 1e-9)) for r in rows])), 1)

    # 3) 谐波剖面
    hp = harmonic_profile(x, sr, f0t)
    res["harmonicProfile"] = hp
    if hp:
        res["harmonicSummary"] = {
            "hnrDbMedian": round(float(np.median([r["hnrDb"] for r in hp])), 1),
            "hnrDbP05": round(float(np.percentile([r["hnrDb"] for r in hp], 5)), 1),
            "hnrDbP95": round(float(np.percentile([r["hnrDb"] for r in hp], 95)), 1),
            "residualPctMedian": round(float(np.median([r["residualPctOfTotal"] for r in hp])), 1),
            "bandMedian": {k: round(float(np.median([r["residualByBandPct"][k] for r in hp])), 1)
                           for k in hp[0]["residualByBandPct"]},
            "h2minusH1_dB_median": round(float(np.median([r["h2minusH1_dB"] for r in hp if r["h2minusH1_dB"] is not None])), 1),
        }

    # 4) 低频包络
    le = lowband_envelope(x, sr)
    res["lowbandEnvelope"] = le
    lo_db = np.array([r["loDb"] for r in le])
    fu_db = np.array([r["fullDb"] for r in le])
    res["lowbandSummary"] = {"loDbMedian": round(float(np.median(lo_db)), 1),
                             "loDbMin": round(float(lo_db.min()), 1),
                             "loDbMax": round(float(lo_db.max()), 1),
                             "fullDbMedian": round(float(np.median(fu_db)), 1),
                             "loDbP05": round(float(np.percentile(lo_db, 5)), 1),
                             "loDbP95": round(float(np.percentile(lo_db, 95)), 1)}
    # 5) DC 轨迹
    res["dcTrack"] = dc_track(x, sr)
    dcv = np.array([r["dc"] for r in res["dcTrack"]])
    res["dcSummary"] = {"median": round(float(np.median(dcv)), 5), "min": round(float(dcv.min()), 5),
                        "max": round(float(dcv.max()), 5), "std": round(float(dcv.std()), 5)}
    # 6) 幅度直方图（看有没有软饱和/削波重建造成的「贴顶」）
    res["amplitudeHistogram"] = amp_hist(x)
    # 7) 帧间谱相关（相邻帧相似度），掉到低值说明帧间不连续
    win = 1024
    w = np.hanning(win)
    frames = []
    for i in range(0, len(x) // HOP):
        c = i * HOP + HOP // 2
        a = c - win // 2
        seg = np.zeros(win)
        sa, sb = max(0, a), min(len(x), a + win)
        seg[sa - a:sb - a] = x[sa:sb]
        if np.sqrt(np.mean(seg ** 2)) < 1e-3:
            frames.append(None); continue
        frames.append(np.abs(np.fft.rfft(seg * w)))
    cors = []
    for i in range(1, len(frames)):
        if frames[i] is None or frames[i - 1] is None:
            cors.append([round(i * HOP / sr, 4), None]); continue
        a, b = frames[i - 1], frames[i]
        c = float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-30))
        cors.append([round(i * HOP / sr, 4), round(c, 4)])
    res["adjacentFrameSpectralCorr"] = cors
    vals = [c[1] for c in cors if c[1] is not None]
    res["adjacentCorrSummary"] = {"median": round(float(np.median(vals)), 4),
                                  "p01": round(float(np.percentile(vals, 1)), 4),
                                  "min": round(float(np.min(vals)), 4),
                                  "atMin": cors[int(np.argmin([c if c is not None else 9 for c in vals]))][0]}
    s = json.dumps(res, ensure_ascii=False, indent=None, default=float)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(s)
        print("written", out, len(s))
    else:
        print(s[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
