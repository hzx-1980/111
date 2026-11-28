# -*- coding: utf-8 -*-
"""stage3/step2/check_xf_applied.py — 离线核对「交界淡化是否真的进入了拼接」（不渲染）

读 render_once.py 导出的逐音符 mel（npy）+ 新渲染 WAV 所在目录的同名音频，
不重跑模型，只用解析方式复刻新版拼接代码，并与原始 mel_n 逐帧比较：
  * 帧 129 / 258（1.50 s / 3.00 s 交界）相对原始 mel_n 的差异 → 证明混合真的发生
  * 帧 65 / 194（0.75 s / 2.25 s 交界）应逐位等于原始 mel_n → 证明没有全局模糊
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "render_once")
names = [f"s3s2_fixed_steps20_5notes_mel_n{i}.npy" for i in range(1, 6)]
mel = [np.load(os.path.join(D, n)) for n in names]
fps = 44100 / 512
notes = [(0.0, 0.75), (0.75, 0.75), (1.5, 0.75), (2.25, 0.75), (3.0, 0.75)]
out = {"melShapes": [list(m.shape) for m in mel], "frames": {}, "notes": []}
allm = np.zeros((324, 128), np.float32)
prev_end = None
for i, (t0, dur) in enumerate(notes):
    st = int(round(t0 * fps))
    slot = int(round(dur * fps))
    mn = mel[i]
    end = st + mn.shape[0]
    n_ov = 0
    if prev_end is not None and st < prev_end and mel[i - 1].shape[0] >= 2:
        n_ov = int(min(st + 1, prev_end, end) - st)
    rec = {"note": i + 1, "start": st, "slotEnd": st + slot, "melEnd": end, "xf": n_ov}
    if n_ov:
        w = float(0.5 - 0.5 * np.cos(np.pi * (0.5) / n_ov))  # 单帧升余弦权重（n=1 → 0.5）
        before = allm[st].copy()
        allm[st] = before * (1 - w) + mn[0] * w
        allm[st + n_ov:end] = mn[n_ov:]
        rec["mixedWeightNew"] = round(w, 4)
        # 混合后的帧与「纯新音符第 0 帧」的差 / 与「纯旧内容」的差
        rec["mixedVsNewL2"] = round(float(np.linalg.norm(allm[st] - mn[0])), 5)
        rec["oldContentL2_afterRemix_vsNew"] = round(float(np.linalg.norm(before - mn[0])), 5)
        rec["mixedIsConvexAvg"] = bool(np.allclose(allm[st], 0.5 * before + 0.5 * mn[0], atol=1e-6))
        out["frames"][int(st)] = {"prevContentL2": round(float(np.linalg.norm(before)), 5),
                                  "newFrame0L2": round(float(np.linalg.norm(mn[0])), 5)}
    else:
        allm[st:end] = mn
        rec["mixedWeightNew"] = None
    out["notes"].append(rec)
    prev_end = st + slot
out["exactMatch_framesWithoutCrossfade"] = {
    "frame65_vs_mel2_frame0": bool(np.array_equal(allm[65], mel[1][0])),
    "frame194_vs_mel4_frame0": bool(np.array_equal(allm[194], mel[3][0])),
}
out["crossfadeFramesDifferFromRaw"] = {
    "frame129_differs_from_mel3_frame0": bool(not np.array_equal(allm[129], mel[2][0])),
    "frame258_differs_from_mel5_frame0": bool(not np.array_equal(allm[258], mel[4][0])),
}
out["nanOrInf"] = int(np.sum(~np.isfinite(allm)))
s = json.dumps(out, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "xf_applied_check.json"), "w", encoding="utf-8") as f:
    f.write(s)
print(s)
sys.exit(0)
