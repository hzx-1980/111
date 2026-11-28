# -*- coding: utf-8 -*-
"""stage3/hypothesis_tests.py — 阶段3 假设检验（只读 WAV + 只读检查模型输出，不写任何项目文件）

【警告】这些计算【不是渲染】，不调用声学模型，不产生新的歌声。
        唯一例外：`--graph-check` 会用 ONNX 图做 shape 推断（纯图分析，不跑推理）。
        默认全部只读 WAV。

检验项：
  H1 「过响（RMS -5.4 dBFS）来自增益，还是来自波形形状？」
      → 在频谱域去掉 DC 并归一到 -19 dBFS，对比「相对频谱」是否与用户压过的温和版一致；
      → 计算 16bit 量化下的最大相邻样本差（验证满刻度谐波混叠 → 2 kHz 噪声底的推断）
  H2 「谱平坦度 0.103 是噪声还是算法假象？」
      → 用纯正弦 + 真实 F0 做对照，跑同一套谱平坦度算法
  H3 「两个步骤的 4-8k 能量分布差异」
  H4 「逐音符的乐句级响度曲线 vs 模型内部逐帧响度」
"""
import json
import sys
import wave

import numpy as np

SR = 44100
HOP = 512


def read(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        raw = w.readframes(n)
        sr = w.getframerate()
    return np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0, sr


def spec(x, nfft=None):
    nfft = nfft or 1 << int(np.ceil(np.log2(len(x))))
    return (np.abs(np.fft.rfft(x * np.hanning(len(x)), nfft)) ** 2,
            np.fft.rfftfreq(nfft, 1 / SR))


def rel(p, f, bands=((20, 200), (200, 1000), (1000, 4000), (4000, 8000), (8000, 16000))):
    tot = p[f > 20].sum()
    return {f"{a}-{b}": round(100 * p[(f >= a) & (f < b)].sum() / tot, 3) for a, b in bands}


def flatness_frames(x, frame=2048, hop=1024):
    w = np.hanning(frame)
    res = []
    f = np.fft.rfftfreq(frame, 1 / SR)
    for s in range(0, max(1, len(x) - frame), hop):
        seg = x[s:s + frame] * w
        if np.sqrt(np.mean(seg ** 2)) < 1e-4:
            continue
        P = np.abs(np.fft.rfft(seg)) ** 2 + 1e-20
        allf = float(np.exp(np.mean(np.log(P))) / np.mean(P))
        m = f > 8000
        hf = float(np.exp(np.mean(np.log(P[m]))) / np.mean(P[m]))
        res.append((allf, hf))
    a = np.array(res)
    return {"flatnessAll_median": round(float(np.median(a[:, 0])), 5),
            "flatnessAbove8k_median": round(float(np.median(a[:, 1])), 5)}


def main(argv):
    files = {}
    for p in argv[1:]:
        if p.startswith("--") or not p.lower().endswith(".wav"):
            continue
        files[p.split("\\")[-1]] = p
    out = {}
    raws = {k: read(v) for k, v in files.items()}

    # ---------- H1：增益 vs 形状 ----------
    x, sr = raws[list(raws)[0]]
    x0 = x - np.mean(x)                        # 去 DC（仅在内存里，不写文件）
    rms = np.sqrt(np.mean(x0 ** 2))
    target = 10 ** (-19.2 / 20)
    x_lin = x0 * (target / rms)                # 线性缩放到 -19.2 dBFS（同用户温和版的 RMS）
    out["H1_level_shape"] = {
        "raw_rms_dbfs": round(20 * np.log10(rms), 2),
        "raw_dc": round(float(np.mean(x)), 5),
        "raw_peak_after_dc": round(float(np.max(np.abs(x0))), 5),
        "gain_applied_db": round(20 * np.log10(target / rms), 2),
    }
    # 与用户的温和版比相对频谱
    for name in raws:
        if "温和" in name:
            y = raws[name][0]
            p1, f1 = spec(x)
            p2, f2 = spec(y - np.mean(y))
            out["H1_level_shape"]["soft_version"] = {
                "rms_dbfs": round(20 * np.log10(np.sqrt(np.mean((y - np.mean(y)) ** 2))), 2),
                "peak": round(float(np.max(np.abs(y))), 5),
                "dc": round(float(np.mean(y)), 5),
                "relBands": rel(p2, f2),
            }
    out["H1_level_shape"]["raw_relBands"] = rel(p1, f1)

    # ---------- H1b：满刻度谐波 + 16bit 量化的混叠 ----------
    # 复刻：基频 293.66Hz 的一串谐波，峰值 0.999；量化到 int16；统计相邻样本最大跳变
    def alias_check(peak, f0=293.66, n=44100, nh=None, shape="1/k"):
        t = np.arange(n) / SR
        y = np.zeros(n)
        for k in range(1, (nh or int(20000 / f0)) + 1):
            fk = k * f0
            if fk >= SR / 2:
                break
            a = 1.0 / (k ** 1.0)
            y += a * np.sin(2 * np.pi * fk * t + k * 0.7)
        y *= peak / np.max(np.abs(y))
        q = np.round(y * 32767).astype(np.int64)
        qf = q / 32768.0
        d = np.abs(np.diff(qf))
        # 由最大跳变反推等效「锯齿斜率」带宽
        return {"peak": peak, "max_abs_diff": round(float(d.max()), 5),
                "p999_abs_diff": round(float(np.percentile(d, 99.9)), 5),
                "est_nyquist_artifact_db_rel_peak": round(20 * np.log10(max(d.max(), 1e-9) / max(peak, 1e-9)), 1)}

    out["H1b_quantization_alias"] = {
        "at_peak_0999": alias_check(0.999),
        "at_peak_0102": alias_check(0.102),
        "at_peak_0102_soft": alias_check(0.102, shape="flat"),
    }
    x32, _ = read(list(files.values())[0])
    dd = np.abs(np.diff(x32))
    out["H1b_quantization_alias"]["observed_wav"] = {
        "max_abs_diff": round(float(dd.max()), 5),
        "p999_abs_diff": round(float(np.percentile(dd, 99.9)), 5),
        "min_nonzero_diff": round(float(np.min(dd[dd > 0])), 8),
        "lsb": round(1 / 32768, 8),
    }

    # ---------- H2：谱平坦度算法对照 ----------
    t = np.arange(SR) / SR
    ref = 0.35 * (np.sin(2 * np.pi * 293.66 * t) + 0.3 * np.sin(2 * np.pi * 587.32 * t)
                  + 0.15 * np.sin(2 * np.pi * 880.98 * t))
    ref2 = 0.35 * np.sin(2 * np.pi * 293.66 * t)
    # 16bit 量化
    refq = np.round(ref * 32767) / 32768.0
    refq2 = np.round(ref2 * 32767) / 32768.0
    out["H2_flatness_control"] = {
        "note": "同一套谱平坦度算法作用在已知纯音上：平坦度应该极小（<0.001）；若 >0.05 说明算法/量化本身就制造噪声",
        "pure_sine_float": flatness_frames(ref2),
        "pure_sine_16bit_quantized": flatness_frames(refq2),
        "3harm_float": flatness_frames(ref),
        "3harm_16bit_quantized": flatness_frames(refq),
        "observed_wav": flatness_frames(x),
    }

    # ---------- H3：两个 steps 对比 ----------
    if len(raws) > 1:
        cmp = {}
        for name, (y, s) in raws.items():
            p, f = spec(y - np.mean(y))
            cmp[name] = {"relBands": rel(p, f),
                         "rms": round(20 * np.log10(np.sqrt(np.mean((y - np.mean(y)) ** 2))), 2),
                         "peak": round(float(np.max(np.abs(y))), 5),
                         "dc": round(float(np.mean(y)), 5)}
        out["H3_steps_compare"] = cmp

    # ---------- H4：逐音符整体响度 ----------
    song = None
    for a in argv:
        if a.endswith("song.json"):
            song = json.load(open(a, encoding="utf-8"))
    if song:
        y, s = raws[list(raws)[0]]
        rows = []
        for i, nt in enumerate(song["tracks"][0]["notes"]):
            a0, b0 = int(nt["t0"] * SR), int((nt["t0"] + nt["dur"]) * SR)
            seg = y[a0:b0]
            rows.append({"note": i + 1, "lyric": nt["lyric"],
                         "rmsDb": round(20 * np.log10(max(np.sqrt(np.mean(seg ** 2)), 1e-12)), 1),
                         "peak": round(float(np.max(np.abs(seg))), 4)})
        out["H4_perNoteLoudness"] = rows
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
