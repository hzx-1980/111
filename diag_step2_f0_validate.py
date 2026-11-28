# -*- coding: utf-8 -*-
"""stage3/step2/f0_validate.py — P2：音高异常帧【只验证、不改算法】

对 baseline(steps40) 与新渲染(steps20) 两份 WAV 分别做逐 hop 帧自相关 F0，
回答四个问题（全部以数据标注，不下「音高错误」的结论）：
  1. 异常帧(|cents|>50) 是否落在音符交界 (±20 ms)？
  2. 是否与高频瞬态重合（该帧 4–8 kHz 能量占比 vs 全曲中位）？
  3. 是否属于静音 / 辅音（该帧 ±30 ms 内是否有 < -25 dBFS 的帧）？
  4. 是否可能为检测器倍频/半频误判（f0/目标 是否≈2、0.5、4、0.25）？
另附：每个异常帧的「自相关 lag」，用于人工核对是否锁到了错误周期。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import step2_analysis as SA  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
FILES = {
    "baseline_steps40": os.path.join(ROOT, "out", "面包会有的_steps40_short.wav"),
    "fixed_steps20": os.path.join(HERE, "render_once", "s3s2_fixed_steps20_5notes.wav"),
}
song = json.load(open(os.path.join(ROOT, "src", "song.json"), encoding="utf-8"))
notes = song["tracks"][0]["notes"]
BOUNDS = SA.BOUNDS

res = {"method": "frame autocorrelation (1024 win, hop 512), first peak >= 0.9*max",
       "note_on_detector_vs_real_pitch": "本表给出的是【检测器读数】；是否等于实际音高需另证，不能直接等同",
       "files": {}}
for tag, p in FILES.items():
    x, sr, _, _ = SA.read_wav(p)
    rows = SA.frame_f0(x, sr)
    hi = SA.band_features(x, sr)
    hi_med = float(np.median([h for h in hi if h is not None]))
    per = []
    bad = []
    for i, nt in enumerate(notes):
        a, b = nt["t0"], nt["t0"] + nt["dur"]
        ref = 440.0 * 2 ** ((nt["midi"] - 69) / 12)
        rr = [r for r in rows if a <= r["t"] < b]
        good = [r for r in rr if r["f0"] > 0 and r["conf"] >= 0.5]
        c = np.array([1200 * np.log2(r["f0"] / ref) for r in good]) if good else np.array([])
        ov = [r for r in good if abs(1200 * np.log2(r["f0"] / ref)) > 50]
        per.append({"note": i + 1, "lyric": nt["lyric"], "midi": nt["midi"], "targetHz": round(ref, 2),
                    "frames": len(rr), "voiced": len(good),
                    "medianCents": round(float(np.median(c)), 1) if len(c) else None,
                    "p95AbsCents": round(float(np.percentile(np.abs(c), 95)), 1) if len(c) else None,
                    "framesOver50c": len(ov),
                    "over50cTimes": [r["t"] for r in ov]})
        for r in ov:
            ratio = r["f0"] / ref
            cents = float(1200 * np.log2(ratio))
            near_sil = any(z["rmsDb"] < -25 for z in rows if abs(z["t"] - r["t"]) < 0.03)
            d_b = min(abs(r["t"] - bb) for bb in BOUNDS)
            octdev = min(abs(ratio - 2), abs(ratio - 0.5), abs(ratio - 4), abs(ratio - 0.25),
                         abs(ratio - 1.5), abs(ratio - 1 / 3))
            bad.append({"note": i + 1, "lyric": nt["lyric"], "t": r["t"], "frame": r["frame"],
                        "f0": r["f0"], "targetHz": round(ref, 2), "cents": round(cents, 1),
                        "ratio": round(ratio, 3), "conf": r["conf"], "lagSamples": r["lagIdx"],
                        "distToBoundaryMs": round(d_b * 1000, 1),
                        "inBoundaryZone20ms": bool(d_b <= 0.020),
                        "nearSilentWithin30ms": bool(near_sil),
                        "hi4k8kPct": hi[r["frame"]] if r["frame"] < len(hi) else None,
                        "hiTransientVsMedian_x": round((hi[r["frame"]] / hi_med), 2) if r["frame"] < len(hi) and hi_med > 0 else None,
                        "octaveHalfOrThirdRatioDev": round(float(octdev), 3),
                        "msFromNoteStart": round((r["t"] - nt["t0"]) * 1000, 1)})
    res["files"][tag] = {
        "wav": p, "hi4k8kPct_median": round(hi_med, 2),
        "perNote": per,
        "anomalyCount": len(bad),
        "anomalies": bad,
        "summary": {
            "atBoundary20ms": int(sum(1 for b_ in bad if b_["inBoundaryZone20ms"])),
            "nearSilent": int(sum(1 for b_ in bad if b_["nearSilentWithin30ms"])),
            "octaveFoldLikely": int(sum(1 for b_ in bad if b_["octaveHalfOrThirdRatioDev"] < 0.06)),
            "hiTransient_x_ge2": int(sum(1 for b_ in bad if (b_["hiTransientVsMedian_x"] or 0) >= 2)),
        },
    }
    print(tag, json.dumps(res["files"][tag]["summary"], ensure_ascii=False), "n=", len(bad), flush=True)

with open(os.path.join(HERE, "f0_validation.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1, default=float)
print("written", os.path.join(HERE, "f0_validation.json"))
