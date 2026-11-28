# -*- coding: utf-8 -*-
"""stage3/step2/render_once.py — Stage 3 第二步：唯一一次受控短歌声渲染（steps=20，5 音符 3.75 s）

约束（用户规定）：
  * 只渲染一次；不自动重试；不渲染多份候选
  * 每个音符后检查可用物理内存；< 350 MB 立即中止（不杀任何其它进程）
  * 只读 E:\\svs；所有输出写到 stage3/step2/render_once/
  * 完整日志写 render_log.txt（逐行 flush），不覆盖历史 Stage 2/3 文件
用法（无需任何环境变量，脚本自己设置 sys.path）:
  python stage3/step2/render_once.py
"""
import ctypes
import json
import os
import sys
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))

import numpy as np  # noqa: E402
import engines  # noqa: E402

OUTDIR = os.path.join(HERE, "render_once")
OUT_WAV = os.path.join(OUTDIR, "s3s2_fixed_steps20_5notes.wav")
LOG = os.path.join(HERE, "render_log.txt")


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def mem():
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"loadPct": int(m.dwMemoryLoad), "availMB": int(m.ullAvailPhys / 1048576),
            "totalMB": int(m.ullTotalPhys / 1048576)}


def log(msg, **kw):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    if kw:
        line += " " + json.dumps(kw, ensure_ascii=False, default=float)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def wav_probe(path):
    with wave.open(path, "rb") as w:
        return {"nchannels": w.getnchannels(), "sampwidth": w.getsampwidth(),
                "framerate": w.getframerate(), "nframes": w.getnframes(),
                "bytes": os.path.getsize(path)}


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    if os.path.exists(OUT_WAV):
        log("ABORT: 目标 WAV 已存在，拒绝覆盖（本阶段只允许一次渲染）", wav=OUT_WAV)
        return 9
    if os.path.exists(LOG):
        # 保留旧日志，改写到唯一文件名（不覆盖历史记录）
        pass
    log("=== Stage3 step2 受控渲染开始（唯一一次）===", pid=os.getpid(), python=sys.version.split()[0],
        numpy=np.__version__)
    m0 = mem()
    log("内存(开始)", **m0)

    song_path = os.path.join(ROOT, "src", "song.json")
    with open(song_path, encoding="utf-8") as f:
        song = json.load(f)
    notes = song["tracks"][0]["notes"]
    end_sec = max(n["t0"] + n["dur"] for n in notes)
    log("歌曲", file=song_path, notes=len(notes), endSec=end_sec,
        steps=20, depth=0.6, threads=3, sampleRate=engines.DEFAULT_SR, hop=engines.HOP)

    eng = engines.DiffSingerEngine(steps=20, depth=0.6, threads=3, max_seconds=600)
    eng.tail_trim = True
    eng.debug_dump = True   # 导出每音符 mel（npy），用于离线核对交界混合是否真的进入拼接
    log("引擎", engine=eng.name, available=eng.available, reason=eng.reason)
    if not eng.available:
        log("ABORT: 引擎不可用")
        return 2

    t_load = time.time()
    try:
        eng._sessions()
    except Exception as e:
        log("ABORT: 模型加载失败", error=f"{type(e).__name__}: {e}")
        return 3
    m1 = mem()
    log("模型加载完成", loadSec=round(time.time() - t_load, 2), **m1)

    plan = eng.plan(song)
    log("静态规划", totalFrames=plan["totalFrames"], durationSec=plan["durationSec"],
        missing=plan["missing"], estAcousticSec=plan["estAcousticSec"], estVocoderSec=plan["estVocoderSec"])

    t_render = time.time()
    mems = []

    def cb(i, n, info):
        m = mem()
        mems.append(m)
        log(f"音符 {i}/{n}", lyric=info["lyric"], midi=info["midi"], melFrames=info["melFrames"],
            keepFull=info.get("keepFull"), startFrame=info.get("startFrame"),
            slotGapFrames=info.get("slotGapFrames"), xfFrames=info.get("xfFrames"),
            acousticSec=info["acousticSec"], availMB=m["availMB"], loadPct=m["loadPct"])
        if m["availMB"] < 350:
            raise MemoryError(f"可用物理内存 {m['availMB']}MB < 350MB，触发内存保护中止，禁止重试")

    try:
        r = eng.render(song, OUT_WAV, on_progress=cb)
    except MemoryError as e:
        log("ABORT: 内存保护", error=str(e), mem=mem())
        return 5
    except Exception as e:
        import traceback
        log("FAIL: 渲染异常（不重试）", error=f"{type(e).__name__}: {str(e)[:400]}")
        log(traceback.format_exc()[-1500:])
        return 6

    total = round(time.time() - t_render, 2)
    log("渲染返回", ok=r["ok"], renderSec=total, error=r["error"], wavPath=r["wavPath"])
    rep = r["report"]
    log("时间轴审计", **rep.get("timeline", {}))
    log("电平", peakPreNorm=rep.get("peakPreNorm"), **rep.get("level", {}))
    log("交叉淡化", **{k: v for k, v in rep.get("crossfade", {}).items() if k != "applied"})
    for a in rep.get("crossfade", {}).get("applied", []):
        log("  淡化交界", **a)
    for n in rep.get("notes", []):
        log("  音符记录", **n)
    log("耗时", acousticSec=rep.get("acousticSec"), vocoderSec=rep.get("vocoderSec"),
        totalSec=rep.get("totalSec"), realTimeFactor=rep.get("realTimeFactor"))
    m2 = mem()
    log("内存(结束)", **m2)
    if r["ok"] and os.path.isfile(OUT_WAV):
        log("WAV " + os.path.abspath(OUT_WAV), **wav_probe(OUT_WAV))
    summary = {"ok": r["ok"], "wav": r["wavPath"], "renderSec": total,
               "mem": {"start": m0, "afterLoad": m1, "perNote": mems, "end": m2},
               "report": rep}
    with open(os.path.join(OUTDIR, "render_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1, default=float)
    log("=== 结束 ===")
    return 0 if r["ok"] else 4


if __name__ == "__main__":
    sys.exit(main())
