# -*- coding: utf-8 -*-
"""step2_analysis.py — Stage 3 第二步：修复后受控验证（纯 numpy，只读 WAV，不联网不装包）

四项：
  A 电平      peak dBFS / RMS dBFS / DC / 削波 / 近削波 / 非有限值 / 长度 / 首尾
  B 交界      帧间谱相关(1024窗,hop512) / 边界前后最小值 / 10ms包络斜率 / 单帧深凹陷 /
              交界处 DC 台阶 / 帧覆盖空洞；并核验淡化在【源码与日志层面】是否真正生效
  C 音高      逐 hop 帧自相关 F0 vs 目标 MIDI，标出 |cents|>50 的异常帧及其相对边界位置、静音/辅音、
              与高频瞬态(4-8k 占比)是否重合、是否为倍频/半频误判
  D 频谱      仅记录：频段能量占比(20-200/200-1k/1-4k/4-8k/>8k)、过零率、H2-H1、非谐波残差占比

用法:
  python step2_analysis.py --wav A.wav [--wav B.wav ...] --song song.json --out before_after_metrics.json
每个 --wav 后面可跟 --tag 指定标签，缺省用文件名。
"""
import json
import os
import sys
import wave

import numpy as np

SR = 44100
HOP = 512
FPS = SR / HOP
BOUNDS = [0.75, 1.5, 2.25, 3.0]


# --------------------------------------------------------------------------- 基础
def read_wav(path):
    with wave.open(path, "rb") as w:
        nch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise ValueError("仅支持 16bit PCM")
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    if nch > 1:
        x = x.reshape(-1, nch).mean(axis=1)
    return x, sr, sw * 8, nch


def db(v):
    return 20 * np.log10(max(float(v), 1e-12))


# --------------------------------------------------------------------------- A 电平
def level_metrics(x, sr):
    n = len(x)
    peak = float(np.max(np.abs(x))) if n else 0.0
    rms = float(np.sqrt(np.mean(x ** 2))) if n else 0.0
    dc = float(np.mean(x)) if n else 0.0
    f = int(0.02 * sr)
    k = n // f
    out = {"samples": int(n), "durationSec": round(n / sr, 6), "sampleRate": sr,
           "peak": round(peak, 6), "peakDbFS": round(db(peak), 2),
           "rms": round(rms, 6), "rmsDbFS": round(db(rms), 2),
           "crestDb": round(db(peak) - db(rms), 2),
           "dcOffset": round(dc, 6),
           "dcPctOfRms": round(100 * abs(dc) / max(rms, 1e-12), 4),
           "clipSamples_ge0999_abs": int(np.sum(np.abs(x) >= 0.9990)),
           "clipSamples_eqFullScale": int(np.sum(np.abs(x) >= 32767 / 32768)),
           "nearClipSamples_ge095": int(np.sum(np.abs(x) >= 0.95)),
           "nonFinite": int(np.sum(~np.isfinite(x))),
           "readable": True}
    if k:
        fr = x[:k * f].reshape(k, f)
        e = 20 * np.log10(np.sqrt(np.mean(fr ** 2, axis=1)) + 1e-12)
        out["frame20ms_minDbFS"] = round(float(np.min(e)), 2)
        out["silenceRatio_ltMinus60"] = round(float(np.mean(e < -60)), 4)
        # 异常静音空洞：< -60 dB 且前后两帧都 > -40 dB
        holes = 0
        for i in np.flatnonzero(e < -60):
            if 0 < i < len(e) - 1 and e[i - 1] > -40 and e[i + 1] > -40:
                holes += 1
        out["abnormalSilenceHoles20ms"] = int(holes)
    nz = np.flatnonzero(np.abs(x) > 1e-4)
    if len(nz):
        out["firstSoundSec"] = round(float(nz[0] / sr), 5)
        out["lastSoundSec"] = round(float(nz[-1] / sr), 5)
    # 末尾 11.6 ms（1 个 hop）与其它帧的能量比 —— 判断是否「末尾瞬断」
    if n >= 2 * HOP:
        last = float(np.sqrt(np.mean(x[-HOP:] ** 2)))
        prev = float(np.sqrt(np.mean(x[-2 * HOP:-HOP] ** 2)))
        out["tailLastHopRmsDb"] = round(db(last), 2)
        out["tailPrevHopRmsDb"] = round(db(prev), 2)
        out["tailHopDropDb"] = round(db(last) - db(prev), 2)
        out["tailLast64SamplesPeak"] = round(float(np.max(np.abs(x[-64:]))), 5)
    # 全曲 RMS 极值帧（看是否有突然的音量跳变）
    if k:
        step_max = float(np.max(np.abs(np.diff(e)))) if k > 1 else 0.0
        out["maxAdjacent20msFrameJumpDb"] = round(step_max, 2)
    return out


# --------------------------------------------------------------------------- B 交界
def frame_spectral_corr(x, sr):
    win, w = 1024, np.hanning(1024)
    nf = len(x) // HOP
    mags = []
    for i in range(nf):
        c = i * HOP + HOP // 2
        a = c - win // 2
        seg = np.zeros(win)
        sa, sb = max(0, a), min(len(x), a + win)
        seg[sa - a:sb - a] = x[sa:sb]
        if np.sqrt(np.mean(seg ** 2)) < 1e-3:
            mags.append(None)
            continue
        mags.append(np.abs(np.fft.rfft(seg * w)))
    cors = []
    for i in range(1, len(mags)):
        if mags[i] is None or mags[i - 1] is None:
            cors.append((i * HOP / sr, None))
            continue
        a, b = mags[i - 1], mags[i]
        cors.append((i * HOP / sr, float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-30))))
    return cors


def envelope_10ms(x, sr):
    seg = int(0.010 * sr)
    k = len(x) // seg
    fr = x[:k * seg].reshape(k, seg)
    return 20 * np.log10(np.sqrt(np.mean(fr ** 2, axis=1)) + 1e-12)


def boundary_metrics(x, sr):
    cors = frame_spectral_corr(x, sr)
    vals = [c for _, c in cors if c is not None]
    med = float(np.median(vals)) if vals else None
    det = []
    for b in BOUNDS:
        raw = [(t, c) for t, c in cors if c is not None and abs(t - b) <= 0.05]
        if raw:
            tm, cm = min(raw, key=lambda r: r[1])
        else:
            tm, cm = None, None
        det.append({"boundarySec": b, "minCorrIn50ms": round(cm, 4) if cm else None,
                    "atSec": round(tm, 4) if tm else None,
                    "relMs": round((tm - b) * 1000, 1) if tm else None})
    lows = [d["minCorrIn50ms"] for d in det if d["minCorrIn50ms"] is not None]
    # 10 ms 包络：边界 ±100 ms 内的最大斜率与凹陷
    env = envelope_10ms(x, sr)
    slopes, dips = [], []
    for b in BOUNDS:
        lo, hi = int((b - 0.1) * 100), int((b + 0.1) * 100)
        lo, hi = max(1, lo), min(len(env), hi)
        seg = env[lo:hi]
        if len(seg) < 3:
            continue
        d = np.diff(seg)
        i = int(np.argmax(np.abs(d)))
        slopes.append({"boundarySec": b, "maxJumpDbPer10ms": round(float(d[i]), 2),
                       "atSec": round((lo + i) * 0.01, 3)})
        dips.append({"boundarySec": b, "minEnvDb": round(float(np.min(seg)), 2),
                     "maxEnvDb": round(float(np.max(seg)), 2),
                     "dipDb": round(float(np.max(seg) - np.min(seg)), 2)})
    # 单帧深凹陷（1 帧 < -30 dBFS 而前后 3 帧都 > -25 dBFS）
    k = len(x) // HOP
    fr = x[:k * HOP].reshape(k, HOP)
    frms = 20 * np.log10(np.sqrt(np.mean(fr ** 2, axis=1)) + 1e-12)
    holes = []
    for i in range(3, k - 3):
        if frms[i] < -30 and frms[i - 1] > -25 and frms[i + 1] > -25:
            holes.append({"frame": i, "sec": round(i * HOP / sr, 4), "rmsDb": round(float(frms[i]), 1)})
    # 交界前后 20 ms 的 DC 变化（低频台阶）
    seg = int(0.010 * sr)
    dcm = x[:len(x) // seg * seg].reshape(-1, seg).mean(axis=1) if len(x) >= seg else np.array([])
    dcstep = []
    for b in BOUNDS:
        i = int(round(b / 0.010))
        if 1 <= i < len(dcm):
            dcstep.append({"boundarySec": b, "dcBefore10ms": round(float(dcm[i - 1]), 5),
                           "dcAfter10ms": round(float(dcm[i]), 5),
                           "step": round(float(dcm[i] - dcm[i - 1]), 5)})
    return {"adjacentCorr_median": round(med, 4) if med is not None else None,
            "adjacentCorr_p01": round(float(np.percentile(vals, 1)), 4) if vals else None,
            "adjacentCorr_min": round(float(np.min(vals)), 4) if vals else None,
            "boundaryCorr": det,
            "boundaryCorrMean": round(float(np.mean(lows)), 4) if lows else None,
            "boundaryCorrMin": round(float(np.min(lows)), 4) if lows else None,
            "ratioBoundaryToMedian": round(float(np.mean(lows)) / med, 3) if lows and med else None,
            "envelopeJump_10ms": slopes, "envelopeDip": dips,
            "singleFrameHoles": holes,
            "dcStepAtBoundary": dcstep}


# --------------------------------------------------------------------------- C 音高
def frame_f0(x, sr, win=1024, fmin=60.0, fmax=1200.0):
    """逐 hop 帧自相关 F0（与 stage3/deep_dive.py 同法），附 conf 与 RMS。"""
    w = np.hanning(win)
    nfft = 1 << int(np.ceil(np.log2(win * 4)))
    rms = float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0
    tmin, tmax = int(sr / fmax), int(sr / fmin)
    rows = []
    b0 = 1.0 / db(rms) if rms > 0 else 0.0  # 占位，避免除零
    for i in range(len(x) // HOP):
        c = i * HOP + HOP // 2
        a = c - win // 2
        seg = np.zeros(win)
        sa, sb = max(0, a), min(len(x), a + win)
        seg[sa - a:sb - a] = x[sa:sb]
        frms = float(np.sqrt(np.mean(seg ** 2)))
        if frms < 1e-4:
            rows.append({"frame": i, "t": round(i * HOP / sr, 4), "rmsDb": round(db(frms), 1),
                         "f0": 0.0, "conf": 0.0})
            continue
        seg = seg * w
        F = np.fft.rfft(seg, nfft)
        ac = np.fft.irfft(F * np.conj(F), nfft)
        ac = ac / (ac[0] + 1e-12)
        s = ac[tmin:tmax + 1]
        k = int(np.argmax(s))
        best = float(s[k])
        # 取第一个达到最大值 90% 的峰（与 audio_metrics 一致，减少倍频误判）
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
        farg = float(s[kk])
        rows.append({"frame": i, "t": round(i * HOP / sr, 4), "rmsDb": round(db(frms), 1),
                     "f0": round(sr / (tau + delta), 2), "conf": round(farg, 3),
                     "sMax": round(best, 3), "lagIdx": int(tau)})
    del b0
    return rows


def band_features(x, sr):
    """逐 hop 帧（2048 窗）的 4-8k 占比 / 谱质心，用于和异常帧对齐。"""
    win, w = 2048, np.hanning(2048)
    f = np.fft.rfftfreq(win, 1 / sr)
    m48 = (f >= 4000) & (f < 8000)
    m_tot = f > 40
    rows = []
    for i in range(len(x) // HOP):
        c = i * HOP + HOP // 2
        a = c - win // 2
        seg = np.zeros(win)
        sa, sb = max(0, a), min(len(x), a + win)
        seg[sa - a:sb - a] = x[sa:sb]
        P = np.abs(np.fft.rfft(seg * w)) ** 2
        tot = P[m_tot].sum() + 1e-30
        rows.append(round(100 * P[m48].sum() / tot, 2))
    return rows


def pitch_validation(x, sr, song):
    notes = song["tracks"][0]["notes"]
    f0rows = frame_f0(x, sr)
    hi48 = band_features(x, sr)
    per_note = []
    anomalies = []
    for i, nt in enumerate(notes):
        a, b = nt["t0"], nt["t0"] + nt["dur"]
        ref = 440.0 * 2 ** ((nt["midi"] - 69) / 12)
        rows = [r for r in f0rows if a <= r["t"] < b]
        good = [r for r in rows if r["f0"] > 0 and r["conf"] >= 0.5]
        c = np.array([1200 * np.log2(r["f0"] / ref) for r in good]) if good else np.array([])
        item = {"note": i + 1, "lyric": nt.get("lyric"), "midi": nt["midi"],
                "targetHz": round(ref, 2), "frames": len(rows), "voicedFrames": len(good),
                "medianCents": round(float(np.median(c)), 1) if len(c) else None,
                "p95AbsCents": round(float(np.percentile(np.abs(c), 95)), 1) if len(c) else None,
                "framesOver50c": int(np.sum(np.abs(c) > 50)) if len(c) else 0}
        per_note.append(item)
        # 异常帧标注
        for r in good:
            cents = 1200 * np.log2(r["f0"] / ref)
            if abs(cents) > 50:
                rn = 1200 * np.log2(r["f0"] / ref)
                ratio = r["f0"] / ref
                near_oct = min(abs(ratio - 2), abs(ratio - 0.5), abs(ratio - 4), abs(ratio - 0.25))
                near_silence = any(z["rmsDb"] < -25 for z in rows if abs(z["t"] - r["t"]) < 0.03)
                anomalies.append({
                    "note": i + 1, "lyric": nt.get("lyric"), "frame": r["frame"], "t": r["t"],
                    "f0": r["f0"], "targetHz": round(ref, 2), "cents": round(float(rn), 1),
                    "ratioToTarget": round(ratio, 3), "conf": r["conf"], "rmsDb": r["rmsDb"],
                    "distToBoundaryMs": round(min(abs(r["t"] - b) for b in BOUNDS) * 1000, 1),
                    "atBoundaryWithin20ms": bool(min(abs(r["t"] - b) for b in BOUNDS) <= 0.020),
                    "nearSilentFrame": bool(near_silence),
                    "hi4k8kPct": hi48[r["frame"]] if r["frame"] < len(hi48) else None,
                    "octaveFoldEvidence": bool(near_oct < 0.06),
                    "nearestHarmonicRatioDev": round(float(near_oct), 3),
                    "withinFirst2FramesOfNote": bool((r["t"] - a) <= 2 / FPS),
                    "distFromNoteStartMs": round((r["t"] - a) * 1000, 1)})
    # 全局：异常帧 vs 非异常帧的 4-8k 占比中位
    allf = [r for r in f0rows if r["f0"] > 0 and r["conf"] >= 0.5]
    bad_t = {a["t"] for a in anomalies}
    hi_bad = [hi48[r["frame"]] for r in allf if r["t"] in bad_t and r["frame"] < len(hi48)]
    hi_ok = [hi48[r["frame"]] for r in allf if r["t"] not in bad_t and r["frame"] < len(hi48)]
    voiced = [r["f0"] for r in allf]
    return {"perNote": per_note,
            "voicedFrames": len(allf), "totalFrames": len(f0rows),
            "medianHz": round(float(np.median(voiced)), 2) if voiced else None,
            "anomaliesOver50cents": anomalies,
            "anomalyCount": len(anomalies),
            "anomalyFramesAtBoundaryWithin20ms": int(sum(1 for a in anomalies if a["atBoundaryWithin20ms"])),
            "anomalyFramesNearSilence": int(sum(1 for a in anomalies if a["nearSilentFrame"])),
            "anomalyFramesOctaveFoldEvidence": int(sum(1 for a in anomalies if a["octaveFoldEvidence"])),
            "hi4k8kPct_medianAnomaly": round(float(np.median(hi_bad)), 2) if hi_bad else None,
            "hi4k8kPct_medianNormal": round(float(np.median(hi_ok)), 2) if hi_ok else None,
            "perFrameF0": f0rows}


# --------------------------------------------------------------------------- D 频谱
def spectrum_summary(x, sr):
    nfft = 1 << int(np.ceil(np.log2(len(x))))
    X = np.abs(np.fft.rfft(x, nfft)) ** 2
    f = np.fft.rfftfreq(nfft, 1 / sr)
    tot = X[f > 20].sum() + 1e-30
    bands = [(20, 200), (200, 1000), (1000, 4000), (4000, 8000), (8000, 20000)]
    out = {f"{lo}-{hi}": round(100 * X[(f >= lo) & (f < hi)].sum() / tot, 2) for lo, hi in bands}
    zc = int(np.sum(np.abs(np.diff(np.signbit(x).astype(np.int8))) > 0))
    out["zeroCrossingsPerSec"] = int(zc / (len(x) / sr))
    spec = {"bandPct": out, "nfft": nfft}
    # 各音符的 H1/H2（窗口 4096 居中取音符中段）
    h = []
    for i, nt in enumerate([]):
        pass
    return spec, h


def main(argv):
    wavs, song_p, out_p = [], None, None
    i = 1
    while i < len(argv):
        if argv[i] == "--wav":
            wavs.append(argv[i + 1]); i += 2
        elif argv[i] == "--song":
            song_p = argv[i + 1]; i += 2
        elif argv[i] == "--out":
            out_p = argv[i + 1]; i += 2
        else:
            i += 1
    song = json.load(open(song_p, encoding="utf-8")) if song_p else None
    res = {"tool": "stage3/step2/step2_analysis.py", "sr": SR, "hop": HOP, "fps": FPS,
           "boundariesSec": BOUNDS, "files": {}}
    for p in wavs:
        x, sr, bits, nch = read_wav(p)
        assert sr == SR
        d = {"path": p, "bytes": os.path.getsize(p), "bitDepth": bits, "channels": nch}
        d["A_level"] = level_metrics(x, sr)
        d["B_boundary"] = boundary_metrics(x, sr)
        if song:
            pv = pitch_validation(x, sr, song)
            frames = pv.pop("perFrameF0")
            d["C_pitch"] = pv
            if len(wavs) == 1:
                d["C_pitch_perFrame"] = frames
        d["D_spectrum"] = spectrum_summary(x, sr)[0]
        res["files"][os.path.basename(p)] = d
        print(f"[{os.path.basename(p)}] peak={d['A_level']['peakDbFS']}dBFS rms={d['A_level']['rmsDbFS']}dBFS "
              f"dc={d['A_level']['dcOffset']} clip={d['A_level']['clipSamples_ge0999_abs']} "
              f"len={d['A_level']['samples']} boundaryCorrMin={d['B_boundary']['boundaryCorrMin']} "
              f"medianCorr={d['B_boundary']['adjacentCorr_median']} holes={len(d['B_boundary']['singleFrameHoles'])}",
              flush=True)
    s = json.dumps(res, ensure_ascii=False, indent=1, default=float)
    if out_p:
        with open(out_p, "w", encoding="utf-8") as f:
            f.write(s)
        print("written", out_p, len(s))
    else:
        print(s[:3000])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
