# -*- coding: utf-8 -*-
"""engines.py — 统一引擎适配层

对外唯一入口：
    render(songJson: dict | path, engine="auto", outDir=..., **opts) -> {
        ok: bool, wavPath: str|None, durationSec: float, sampleRate: int,
        error: str|None, report: dict
    }

设计要点（对应「神经路线为主、拼接路线为备选、引擎必须可替换」）：
  * Engine 基类只约定 4 个方法：probe() / capabilities() / plan(song) / render(song, out, **opts)
  * DiffSingerEngine  : 现有 Qixuan ONNX 神经引擎（主路线）
  * CantorEngine      : UTAU 拼接（备选）。本机未安装 cantor 可执行文件 → available=False，
                        只做「参数映射 + 命令行生成」的桩，绝不假装渲染过。
  * MockEngine        : 离线正弦波，用来验证适配层管线本身（不产生任何歌声）

严格约束：
  * 只读 E:\\svs（不写字、不改名、不移动）
  * 不下载、不装包、不调网络
"""
import json
import os
import sys
import time
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

VB_ROOT = r"E:\svs\qixuan\Qixuan_v2.7.0_DiffSinger_OpenUtau"
ACOUSTIC = os.path.join(VB_ROOT, "0101_qixuan_muon1_acoustic.qixuan.onnx")
VOCODER = r"E:\svs\vocoder_2025.02.onnx"
DSDICT_ZH = os.path.join(VB_ROOT, "dsdur", "dsdict-zh.yaml")
PHONEMES_JSON = os.path.join(VB_ROOT, "0101_qixuan_muon1_acoustic.phonemes.json")
LANGUAGES_JSON = os.path.join(VB_ROOT, "0101_qixuan_muon1_acoustic.languages.json")

DEFAULT_SR = 44100
HOP = 512


# ----------------------------------------------------------------------------- 基类
class Engine:
    name = "base"
    available = False
    reason = ""

    def probe(self):
        return {"engine": self.name, "available": self.available, "reason": self.reason}

    def capabilities(self):
        return {}

    def plan(self, song):
        raise NotImplementedError

    def render(self, song, out_path, **opts):
        raise NotImplementedError


def _result(ok, wav_path=None, duration=0.0, sr=0, error=None, report=None):
    return {"ok": bool(ok), "wavPath": wav_path, "durationSec": float(duration),
            "sampleRate": int(sr), "error": error, "report": report or {}}


def _make_sessions(threads=3, level="ORT_ENABLE_ALL"):
    """创建 acoustic + vocoder 会话。level 用于回退（ORT_DISABLE_ALL 等价于直接解释图）。"""
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = int(threads)
    so.inter_op_num_threads = 1
    so.graph_optimization_level = getattr(ort.GraphOptimizationLevel, level)
    so.enable_mem_pattern = False
    so.enable_cpu_mem_arena = False
    sa = ort.InferenceSession(ACOUSTIC, so, providers=["CPUExecutionProvider"])
    sv = ort.InferenceSession(VOCODER, so, providers=["CPUExecutionProvider"])
    return so, sa, sv


# 模型图结构（已用 onnx 读取计算图并在真机实测确认）：
#   f0 / breathiness / voicing / gender / velocity 声明形状 [1, n_frames]，
#   但 /fs2/Unsqueeze_4 等节点对 breathiness 做 Unsqueeze(axis=2) 后与 f0 相乘（后无 Squeeze）。
#   ⇒ graph optimizer 把「声部条件」当成 [1, n_tokens] 的 token 级张量，最终 mel 帧数 = T × F
#     （T = token 数，F = 传入条件数组长度）。
#   真机实测：T=4, F=130 → mel 520 帧（真实音频 325 帧）→ 前 2 个音符音高正确、之后全部静音。
#   F == T 时 mel 正常 —— 这正是历史脚本"能跑"的原因，也是除 2 步采样之外的第二个结构性错误。
#   ⇒ 本引擎改为「逐音符独立渲染 + 时间轴拼接」：每音符一个 phoneme 块（T 个 token），
#     条件数组长度也 = T，恒满足 T == F；音符的 rest 丢弃，只用元音尾帧做交叉淡化。
COND_LAYOUT = "T"


# ------------------------------------------------------------------------- 电平管理（P0-1）
# 安全上限：-1 dBFS = 0.8913。旧行为是「peak > 0.999 就整体归一到 0.999（≈满刻度）」，
# 那是一个「自动把音频顶到满刻度」的默认策略：模型原始输出 peak 1.013 > 1.0 时，
# 它把全部 5 个音符统一放大 0.98 倍并逼近 0 dBFS（近削波 7905 样本），且完全不处理 DC。
# 新策略：
#   1) 去 DC（减去均值）；
#   2) 只在「去 DC 后峰值 > 上限」时做**一次线性缩放**；未超限时**不做任何放大**；
#   3) 不做 RMS 硬归一（-16 dBFS 只作为试听参考条件，不是目标）；
#   4) 不压缩、不限幅、不加高通、不改采样率。
PEAK_CEILING_DBFS = -1.0
PEAK_CEILING = 10.0 ** (PEAK_CEILING_DBFS / 20.0)   # 0.891251


def _write_wav(path, wav, sr):
    wav = np.asarray(wav, dtype=np.float32).reshape(-1)
    peak_raw = float(np.max(np.abs(wav))) if wav.size else 0.0
    if not np.all(np.isfinite(wav)):
        raise ValueError("wav 含 NaN/Inf，拒绝写出")

    # (1) 去 DC —— 唯一的一处偏移量修正，之后不再叠加任何归一化
    dc = float(np.mean(wav)) if wav.size else 0.0
    wav = wav - np.float32(dc)
    peak_dc_removed = float(np.max(np.abs(wav))) if wav.size else 0.0

    # (2) 只做「下限保护」，即峰值超限时的一次线性缩放
    gain = 1.0
    if peak_dc_removed > PEAK_CEILING:
        gain = PEAK_CEILING / peak_dc_removed
        wav = wav * np.float32(gain)
    # 未超限 → gain 保持 1.0，不做任何放大

    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    # 到 16bit 量化本身就是 clip：缩放后峰值已在 0.8913，此处 clip 理论上是恒等
    pcm = np.clip(wav, -1.0, 1.0)
    pcm16 = (pcm * 32767.0 + np.where(pcm >= 0, 0.5, -0.5)).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm16.tobytes())
    return {"peakPreNorm": peak_raw,          # 模型原始输出峰值（对照 Stage 3 第一步的 1.01314）
            "dcRemoved": dc,
            "peakDcRemoved": peak_dc_removed,
            "ceiling": PEAK_CEILING,
            "gain": gain,
            "rescaled": bool(gain != 1.0),
            "samples": int(wav.size)}


def _f0_from_notes(song, n_frames, fps):
    """按音符时间轴生成 per-frame f0（Hz）。清辅音段用 glottal 低值，过渡平滑。"""
    bpm = float(song["meta"]["bpm"])
    notes = sorted(song["tracks"][0]["notes"], key=lambda n: n["t0"])
    f0 = np.full(n_frames, 0.0, dtype=np.float32)
    for n in notes:
        a = int(round(n["t0"] * fps))
        b = int(round((n["t0"] + n["dur"]) * fps))
        b = min(b, n_frames)
        if b <= a:
            continue
        hz = 440.0 * 2.0 ** ((n["midi"] - 69) / 12.0)
        f0[a:b] = hz
    del bpm
    return f0


# ----------------------------------------------------------------------------- DiffSinger
class DiffSingerEngine(Engine):
    """Qixuan v2.7.0 DiffSinger 声学模型 + pc_nsf_hifigan 声码器（纯 CPU onnxruntime）。

    只加载 acoustic + vocoder（与历史脚本一致）。dur/linguistic/pitch/variance 四个模型
    本阶段未接入（需要 256 维 encoder 链路与 word_div/word_dur 构造），时长走启发式分配。
    """
    name = "diffsinger-onnx"

    def __init__(self, steps=40, depth=0.6, threads=3, seg_max_frames=700,
                 max_seconds=300.0, breathiness=0.0, gender=0.0, seed_noise=0.0):
        self.steps = int(steps)
        self.depth = float(depth)
        self.threads = int(threads)
        self.seg_max_frames = int(seg_max_frames)
        self.max_seconds = float(max_seconds)
        self.breathiness = float(breathiness)
        self.gender = float(gender)
        self.sa = None
        self.sv = None
        self.available = all(os.path.isfile(p) for p in (ACOUSTIC, VOCODER, DSDICT_ZH, PHONEMES_JSON))
        if not self.available:
            self.reason = "缺少模型/词典文件"
        else:
            self.reason = f"steps={self.steps} depth={self.depth} threads={self.threads}"

    def capabilities(self):
        return {"neural": True, "voicebank": "Qixuan v2.7.0 (DiffSinger muon1)",
                "formats": ["song.json"], "sampleRate": DEFAULT_SR, "hop": HOP,
                "params": {"breathiness": "yes", "voicing": "yes", "gender": "yes",
                           "velocity": "yes", "depth": "yes", "steps": "yes", "vibrato": "heuristic"},
                "modelsUsed": ["acoustic", "vocoder"], "modelsUnused": ["dur", "linguistic", "pitch", "variance"],
                "cpuOnly": True, "gpu": False}

    def _sessions(self):
        if self.sa is None:
            self.so, self.sa, self.sv = _make_sessions(self.threads)
        return self.sa, self.sv

    # ---- 时长分配：辅音短、元音长 ----
    @staticmethod
    def _alloc(phonemes, frames):
        n = len(phonemes)
        if n <= 1:
            return 0, frames
        cons = min(max(3, int(round(0.055 * DEFAULT_SR / HOP))),
                   max(3, frames // 3))
        return cons, max(3, frames - cons)

    # ---- 单音符规划 ----
    def note_plan(self, note, syllable):
        """返回单音符渲染参数：tokens, attrs(T 长度条件), token_frames, note_start, note_end"""
        fps = DEFAULT_SR / HOP
        n_frames = max(3, int(round(note["dur"] * fps)))
        phon = syllable["phonemes"]
        ids = syllable["ids"]
        cons, vowel = self._alloc(phon, n_frames)
        ntok = len(phon)
        hz = 440.0 * 2.0 ** ((note["midi"] - 69) / 12.0)
        f0 = [hz] * ntok
        voice = []
        for p in phon:
            tail = p.split("/")[-1]
            if tail in ("m", "n", "ng"):
                voice.append(0.55)
            elif tail in ("b", "c", "ch", "d", "f", "g", "h", "j", "k", "l", "p", "q",
                          "r", "s", "sh", "t", "x", "z", "zh"):
                voice.append(0.0)
            else:
                voice.append(1.0)
        vel = float(note.get("vel", 1.0) or 1.0)
        return {"tokens": ids, "phonemes": phon, "ntok": ntok,
                "durations": [cons] + [vowel] * (ntok - 1),
                "f0": f0, "voicing": voice,
                "breathiness": [float(note.get("breath", 0.0) or 0.0)] * ntok,
                "velocity": [vel] * ntok,
                "gender": [float(note.get("gender", self.gender))] * ntok,
                "consFrames": cons, "vowelFrames": vowel, "frames": n_frames,
                "t0": note["t0"], "dur": note["dur"], "midi": note["midi"],
                "lyric": note.get("lyric")}

    def plan(self, song):
        """静态规划（不跑模型），用于验证 / 估算耗时。"""
        import phonemize
        fps = DEFAULT_SR / HOP
        notes = []
        missing = []
        for ti, ni, n, s in phonemize.song_syllables(song):
            missing.extend(s["missing"])
            np_ = self.note_plan(n, s)
            np_["index"] = ni
            np_["pinyin"] = s["pinyin"]
            notes.append(np_)
        total = sum(x["frames"] for x in notes)
        return {"notes": notes, "missing": missing, "fps": fps, "totalFrames": total,
                "durationSec": round(total / fps, 3),
                "estAcousticSec": round(total / 12.3 * self.steps / 8.0, 1),
                "estVocoderSec": round(total * 0.071, 1)}

    def render(self, song, out_path, on_progress=None, **opts):
        import phonemize
        self._sessions()
        fps = DEFAULT_SR / HOP
        lang = phonemize.load()["langs"]["zh"]
        t_start = time.time()
        plan = self.plan(song)
        if plan["missing"]:
            return _result(False, None, 0, DEFAULT_SR,
                           error=f"歌词无法音素化: {plan['missing']}", report=plan)
        notes = plan["notes"]
        end_sec = max(n["t0"] + n["dur"] for n in notes)
        # [P1 时间轴] 原为 round(end_sec*fps)+1 —— 用 round 可能少 1 帧，末尾 11.6 ms 被截。
        # 改为 ceil：保证覆盖到最后一个音符的末尾帧。只是取整方向的修正，不补静音、不动采样率。
        total_frames = int(np.ceil(end_sec * fps - 1e-6)) + 1
        mel_all = np.zeros((total_frames, 128), dtype=np.float32)
        f0_all = np.zeros(total_frames, dtype=np.float32)
        notes_report = []
        xf = 0.015          # 交叉淡化时长（秒），【必须】换算成帧：15 ms × 86.13 fps ≈ 1.29 → 1 帧
        xf_f = max(1, int(round(xf * fps)))   # ← 旧代码把 xf_f 算在音符循环里、却从未使用
        xf_applied = []     # [P0-2] 真正执行过淡化的交界记录（可审计）
        min_old = max(2, xf_f + 1)  # 旧音符至少留 1 个未混合帧，避免「大面积混合」
        prev_end_slot = None    # 上一个音符的「逻辑占位终点帧」（start + slot）
        prev_mel_len = 0        # 上一个音符模型实际产出的 mel 帧数
        prev_idx = None

        for k, npn in enumerate(notes):
            if time.time() - t_start > self.max_seconds:
                partial = out_path.replace(".wav", "_partial.wav")
                try:
                    _write_wav(partial, _vocode(self.sv, mel_all[:max(1, total_frames - 1)], f0_all[:max(1, total_frames - 1)]), DEFAULT_SR)
                except Exception:
                    partial = None
                return _result(False, partial, npn["t0"], DEFAULT_SR,
                               error=(f"超时保护：已用时 {time.time()-t_start:.0f}s > max_seconds="
                                      f"{self.max_seconds:.0f}s，已完成 {k}/{len(notes)} 个音符"),
                               report={"plan": {kk: vv for kk, vv in plan.items() if kk != 'notes'},
                                       "notesDone": notes_report})
            t_note = time.time()
            nt = npn["ntok"]
            durs_row = list(npn["durations"])
            # F 必须等于 durations 之和的前缀（T==F 前缀对齐）；若不等，把差额挪到最后一段
            s_row = sum(durs_row)
            if len(durs_row) > 1 and s_row != npn["consFrames"] + npn["vowelFrames"]:
                durs_row[-1] += (npn["consFrames"] + npn["vowelFrames"]) - s_row
            mf_exp = int(sum(durs_row))
            hz = npn["f0"][0]
            feed = {
                "tokens": np.array([npn["tokens"]], np.int64),
                "languages": np.array([[lang] * nt], np.int64),
                "durations": np.array([durs_row], np.int64),
                "f0": np.full((1, mf_exp), hz, np.float32),
                "breathiness": np.full((1, mf_exp), npn["breathiness"][0], np.float32),
                "voicing": np.zeros((1, mf_exp), np.float32),
                "gender": np.full((1, mf_exp), npn["gender"][0], np.float32),
                "velocity": np.full((1, mf_exp), npn["velocity"][0], np.float32),
                "depth": np.array(self.depth, np.float32),
                "steps": np.array(self.steps, np.int64),
            }
            # voicing 曲线按 token 帧边界铺开（辅音低、元音高），长度必须等于 F
            a = 0
            for ti_, d_ in enumerate(durs_row):
                b = min(mf_exp, a + d_)
                feed["voicing"][0, a:b] = npn["voicing"][ti_]
                a = b
            if a < mf_exp:
                feed["voicing"][0, a:] = npn["voicing"][-1]
            mel = np.asarray(self.sa.run(["mel"], feed)[0], dtype=np.float32)
            mf = mel.shape[1]
            keep_full = npn["consFrames"] + npn["vowelFrames"]
            # 裁不裁掉模型产出的「空白尾」
            keep = min(mf, keep_full) if getattr(self, "tail_trim", True) else mf
            mel = mel[0, :keep]
            hz = npn["f0"][0]
            f0_seg = np.full(keep, hz, np.float32)
            sil = keep - keep_full
            if sil > 0:
                # 尾巴是模型产出的空白段：f0 不打点（按 AP 处理），避免静音被强行谐波激励
                f0_seg[keep - sil:] = 0.0
            if getattr(self, "debug_dump", False):
                np.save(out_path.replace(".wav", f"_mel_n{npn['index']+1}.npy"), mel)
            start = int(round(npn["t0"] * fps))
            slot = int(round(npn["dur"] * fps))
            mel_n = mel
            f0_n = f0_seg
            # 只铺 mel，不延长 f0：多出的帧给 AP（无浊音）避免音高被拉低
            end = start + mel_n.shape[0]
            if end > total_frames:
                total_frames = end
                mel_all = np.pad(mel_all, ((0, end - mel_all.shape[0]), (0, 0)))
                f0_all = np.pad(f0_all, (0, end - f0_all.shape[0]))
            # ---- [P0-2] 交界交叉淡化：只在「确实有上一音符、且两段在帧级上真的重叠」时执行 ----
            # 旧代码：mel_all[start:end] = mel_n 整块硬覆盖（含上一音符 rest 尾 + 新音符清辅音）。
            # 新代码：若本音符在整个 slot 内都被上一音符的 mel 覆盖，则取重叠区前的 xf_f 帧做
            #         升余弦交叉；其余帧仍然硬覆盖。不伪造重叠、不拉长任何片段。
            n_overlap = 0
            prev_valid = (prev_end_slot is not None and start < prev_end_slot
                          and prev_mel_len >= min_old)
            if prev_valid:
                n_overlap = int(min(start + xf_f, prev_end_slot, end) - start)
            if n_overlap > 0:
                # 旧内容在 old_a 处（帧级）已结束：只在 [start, start+n_overlap) 混合
                old_a = start
                new_b = start + n_overlap
                w = 0.5 - 0.5 * np.cos(np.pi * (np.arange(n_overlap, dtype=np.float32) + 0.5)
                                       / float(n_overlap))          # 升余弦，端点 1/(2n)、1-1/(2n)
                wm = w[:, None]
                old_m = mel_all[old_a:new_b].copy()                 # 混合前快照（便于核对）
                mel_all[old_a:new_b] = old_m * (1.0 - wm) + mel_n[0:n_overlap] * wm
                # f0 不做数值平均：前半段用旧音符音高、后半段用新音符音高（分界不落在同一帧中间）
                old_f0 = f0_all[old_a:new_b].copy()
                half = n_overlap // 2
                f0_all[old_a:new_b] = np.where(np.arange(n_overlap) < max(1, half),
                                               old_f0, f0_n[0:n_overlap])
                mel_all[new_b:end] = mel_n[n_overlap:]
                f0_all[new_b:end] = f0_n[n_overlap:]
                xf_applied.append({"note": int(npn["index"]) + 1, "boundarySec": round(float(npn["t0"]), 4),
                                   "xfFrames": int(n_overlap), "xfMs": round(n_overlap / fps * 1000, 2),
                                   "prevEndFrame": int(prev_end_slot), "newStartFrame": int(start),
                                   "mixFrom_frame": int(old_a), "mixTo_frame": int(new_b - 1),
                                   "mixFrom_sec": round(old_a / fps, 4), "mixTo_sec": round((new_b - 1) / fps, 4),
                                   "oldNote": (int(prev_idx) + 1) if prev_idx is not None else None,
                                   "ramp": "raised-cosine-0.5-0.5cos"})
            else:
                # 帧级上无有效重叠（模型产出的音符比 slot 短、或已到整段末尾）→ 不伪造混合，
                # 保持原「整块覆盖」语义。新音符从其起始帧开始覆盖旧内容（含上一音符 rest 尾部），
                # 否则 rest 区 f0=0 会迫使 vocoder 做超低频 AP 激励（~86Hz 嗡鸣）。
                mel_all[start:end] = mel_n
                f0_all[start:end] = f0_n
            notes_report.append({"note": npn["index"] + 1, "lyric": npn["lyric"],
                                 "midi": npn["midi"], "t0": npn["t0"],
                                 "melFrames": int(mel.shape[0]),
                                 "slotFrames": slot,
                                 "keepFull": int(keep_full),
                                 "startFrame": int(start), "startFrameCeil": int(np.ceil(npn["t0"] * fps - 1e-6)),
                                 "endFrame": int(end), "prevEndFrameSlot": (int(prev_end_slot) if prev_end_slot is not None else None),
                                 "slotGapFrames": (int(start - prev_end_slot) if prev_end_slot is not None else None),
                                 "xfFrames": int(n_overlap),
                                 "acousticSec": round(time.time() - t_note, 2)})
            # 记录本音符的占位终点（按「逻辑 slot」而非模型产出长度）供下一个交界判定
            prev_end_slot = start + slot
            prev_mel_len = int(mel_n.shape[0])
            prev_idx = int(npn["index"])
            if on_progress:
                on_progress(k + 1, len(notes), notes_report[-1])

        if getattr(self, "tail_trim", True):
            # [P1] 原为 round(end_sec*fps)。end_sec=3.75 → round(322.98)=323 帧，而 ceil 为 324；
            # 声码器 hop=512 → 每帧 512 样本。用 ceil 覆盖到最后一个音符末尾，末尾不被截断。
            ncut = int(np.ceil(end_sec * fps - 1e-6))
            mel_all = mel_all[:ncut]
            f0_all = f0_all[:ncut]
        t_voc0 = time.time()
        wav = self.sv.run(None, {"mel": mel_all.reshape(1, -1, 128).astype(np.float32),
                                 "f0": f0_all.reshape(1, -1).astype(np.float32)})[0]
        t_voc = time.time() - t_voc0
        info = _write_wav(out_path, wav, DEFAULT_SR)
        elapsed = time.time() - t_start
        wav_len = int(info["samples"])
        report = {
            "engine": self.name, "steps": self.steps, "depth": self.depth,
            "layout": "per-note (T==F)", "frames": int(mel_all.shape[0]) if hasattr(mel_all, 'shape') else 0,
            "audioSec": round(info["samples"] / DEFAULT_SR, 3),
            # [P1 时间轴审计] mel 帧数 / f0 帧数 / hop / 声码器输出样本 / 最终 WAV 样本
            "timeline": {"fps": round(fps, 4), "hop": HOP, "sampleRate": DEFAULT_SR,
                         "endSec": round(end_sec, 4),
                         "totalFramesBefore": int(total_frames),
                         "melFrames": int(mel_all.shape[0]), "f0Frames": int(f0_all.shape[0]),
                         "framesFromEndSec_round": int(round(end_sec * fps)),
                         "framesFromEndSec_ceil": int(np.ceil(end_sec * fps - 1e-6)),
                         "vocoderSamples": int(wav_len),
                         "melFramesTimesHop": int(mel_all.shape[0]) * HOP,
                         "wavSamples": int(wav_len),
                         "vocoderMinusMelHop": int(wav_len - mel_all.shape[0] * HOP)},
            "acousticSec": round(elapsed - t_voc, 2), "vocoderSec": round(t_voc, 2),
            "totalSec": round(elapsed, 2),
            "realTimeFactor": round(elapsed / max(1e-6, info["samples"] / DEFAULT_SR), 2),
            "notes": notes_report, "plan": {k2: v for k2, v in plan.items() if k2 != "notes"},
            "crossfade": {"enabled": True, "xfFramesTarget": int(xf_f),
                          "xfMsTarget": round(xf * 1000, 2), "applied": xf_applied,
                          "appliedCount": len(xf_applied), "hardJointCount": len(notes) - 1 - len(xf_applied)},
            "peakPreNorm": info["peakPreNorm"],
            "level": {"dcRemoved": info["dcRemoved"], "peakDcRemoved": info["peakDcRemoved"],
                      "ceiling": info["ceiling"], "gain": info["gain"],
                      "rescaled": info["rescaled"], "gainDb": round(20 * np.log10(info["gain"]), 3)},
        }
        return _result(True, out_path, info["samples"] / DEFAULT_SR, DEFAULT_SR, None, report)


# ----------------------------------------------------------------------------- Cantor（备选）
class CantorEngine(Engine):
    """UTAU 拼接（TD-PSOLA）。本机未安装 cantor → 只做参数映射与命令行生成。"""
    name = "cantor"

    def __init__(self, exe=None, voicebank_dir=None):
        self.exe = exe or os.environ.get("CANTOR_BIN") or "cantor"
        self.voicebank_dir = voicebank_dir
        import shutil
        self.available = False
        self.reason = ("未安装 cantor 可执行文件（需 Rust 工具链 cargo install，本阶段未获批准）；"
                       "且缺少 oto.ini 格式 UTAU 声库（Qixuan 是 .onnx，Cantor 不支持）")

    def capabilities(self):
        return {"neural": False, "synth": "TD-PSOLA concatenative", "voicebank": "UTAU oto.ini only",
                "formats": ["ust", "ustx", "midi", "musicxml"], "cli": "cantor cover/render/export",
                "mcp": "22 tools", "cpuOnly": True, "available": False}

    def command(self, song, workdir):
        """生成将来可执行的命令行（本阶段不执行）。"""
        midi = os.path.join(workdir, "smoke.mid")
        lyr = os.path.join(workdir, "smoke_lyrics.txt")
        out = os.path.join(workdir, "cantor_out")
        lyrics = "".join(n.get("lyric", "") for n in song["tracks"][0]["notes"] if not n.get("slur"))
        return {"cmd": [self.exe, "cover", "--midi", midi, "--lyrics", lyr,
                        "--style", "natural", "--out", out],
                "lyricsText": lyrics, "needs": ["cantor 二进制", "oto.ini UTAU 声库"]}

    def render(self, song, out_path, **opts):
        return _result(False, None, 0, 0, error="Cantor 未安装/不可用：" + self.reason,
                       report={"engine": self.name, "skipped": True
                               , "plannedCommand": self.command(song, os.path.dirname(os.path.abspath(out_path)))["cmd"]})


# ----------------------------------------------------------------------------- Mock
class MockEngine(Engine):
    """离线正弦合成：只验证 song.json -> 时间轴 -> WAV 的管线，不是歌声。"""
    name = "mock-sine"
    available = True
    reason = "offline test double"

    def capabilities(self):
        return {"neural": False, "purpose": "pipeline test only"}

    def plan(self, song):
        fps = DEFAULT_SR / HOP
        n = max(n["t0"] + n["dur"] for n in song["tracks"][0]["notes"])
        return {"totalFrames": int(round(n * fps)), "durationSec": n}

    def render(self, song, out_path, **opts):
        sr = DEFAULT_SR
        end = max(n["t0"] + n["dur"] for n in song["tracks"][0]["notes"])
        total = int(round(end * sr))
        wav = np.zeros(total, dtype=np.float32)
        for n in song["tracks"][0]["notes"]:
            a = int(n["t0"] * sr)
            b = min(total, int((n["t0"] + n["dur"]) * sr))
            t = np.arange(b - a) / sr
            hz = 440.0 * 2 ** ((n["midi"] - 69) / 12.0)
            env = np.minimum(1.0, np.minimum(t / 0.02, (t[-1] - t) / 0.05)).clip(0.01)
            wav[a:b] = 0.35 * env * np.sin(2 * np.pi * hz * t)
        info = _write_wav(out_path, wav, sr)
        return _result(True, out_path, info["samples"] / sr, sr, None,
                       {"engine": self.name, "mock": True, "samples": info["samples"]})


# ----------------------------------------------------------------------------- 工厂
ENGINES = {"diffsinger-onnx": DiffSingerEngine, "cantor": CantorEngine, "mock-sine": MockEngine}


def get_engine(name="auto", **kw):
    if name == "auto":
        name = "diffsinger-onnx"
    if name not in ENGINES:
        raise ValueError(f"未知引擎 {name}，可选 {list(ENGINES)}")
    return ENGINES[name](**kw)


def render(song_json, engine="auto", out_dir=None, **opts):
    """统一入口。song_json 可为 dict 或 json 文件路径。"""
    if isinstance(song_json, str):
        with open(song_json, encoding="utf-8") as f:
            song_json = json.load(f)
    eng = opts.pop("_engine", None) or get_engine(engine, **{k: v for k, v in opts.items()
                                                             if k in ("steps", "depth", "threads",
                                                                      "seg_max_frames", "max_seconds",
                                                                      "breathiness", "gender")})
    per_opts = {k: v for k, v in opts.items()
                if k in ("max_seconds", "seg_max_frames", "on_progress")}
    title = song_json.get("meta", {}).get("title", "untitled")
    safe = "".join(c for c in title if c.isalnum() or c in "-_") or "untitled"
    out_dir = out_dir or os.path.join(os.path.dirname(HERE), "out")
    out_path = os.path.join(out_dir, f"{safe}_{eng.name}_{getattr(eng, 'steps', '')}.wav".replace("__", "_"))
    t = time.time()
    try:
        res = eng.render(song_json, out_path, **per_opts)
    except Exception as e:
        import traceback
        res = _result(False, None, 0, 0, error=f"{type(e).__name__}: {e}",
                      report={"traceback": traceback.format_exc()[-2000:]})
    res["report"]["wallClockSec"] = round(time.time() - t, 2)
    res["engine"] = eng.name
    return res


if __name__ == "__main__":
    print(json.dumps({"engines": [get_engine(n).probe() for n in ENGINES]}, ensure_ascii=False, indent=2))
