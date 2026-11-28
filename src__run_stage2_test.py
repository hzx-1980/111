# -*- coding: utf-8 -*-
"""run_stage2_test.py — 第二阶段短片段测试执行器（DiffSinger，逐音符渲染，steps 可配）

约束（用户规定）：
  * 单次 < 5 分钟；超时/资源压力明显即停止并汇报
  * 逐音符渲染，每个音符后检查可用内存，压力过大立即中止
  * 只读 E:\\svs，输出只写到工作区 out/
用法: python run_stage2_test.py [--steps 40] [--timeout 300] [--threads 3]
"""
import ctypes
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engines  # noqa: E402
import audio_metrics  # noqa: E402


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
    return {"t": round(time.time() - T0, 1), "loadPct": int(m.dwMemoryLoad),
            "availMB": int(m.ullAvailPhys / 1048576)}


T0 = time.time()


def main(argv):
    def arg(k, d):
        if k not in argv:
            return d
        i = argv.index(k)
        if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
            return d
        return type(d)(argv[i + 1])
    steps = arg("--steps", 40)
    timeout = arg("--timeout", 290.0)
    threads = arg("--threads", 3)
    maxnotes = arg("--maxnotes", 0)   # >0 时只渲染前 N 个音符（冒烟）
    tag = arg("--tag", f"steps{steps}" + (f"_n{maxnotes}" if maxnotes else ""))

    with open(os.path.join(HERE, "song.json"), encoding="utf-8") as f:
        song = json.load(f)
    if maxnotes:
        song = json.loads(json.dumps(song))
        song["tracks"][0]["notes"] = song["tracks"][0]["notes"][:maxnotes]
    out_dir = os.path.join(os.path.dirname(HERE), "out")
    os.makedirs(out_dir, exist_ok=True)
    out_wav = os.path.join(out_dir, f"qixuan_smoke_{tag}.wav")
    log = {"startedAt": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": steps,
           "timeoutSec": timeout, "threads": threads, "notes": len(song["tracks"][0]["notes"]),
           "wav": os.path.abspath(out_wav), "mem": [mem()]}

    eng = engines.DiffSingerEngine(steps=steps, depth=0.6, threads=threads, max_seconds=timeout)
    eng.tail_trim = arg("--tailtrim", True) if "--tailtrim" in argv else True
    if "--fullmel" in argv:
        eng.tail_trim = False
    t0 = time.time()
    try:
        eng._sessions()
    except Exception as e:
        log["error"] = f"模型加载失败: {type(e).__name__}: {e}"
        print(json.dumps(log, ensure_ascii=False, indent=2), flush=True)
        return 1
    log["loadSec"] = round(time.time() - t0, 2)
    log["mem"].append(mem())
    print(f"[load] {log['loadSec']}s {log['mem'][-1]}", flush=True)

    per = []

    def cb(i, n, info):
        m = mem()
        per.append({**info, **m})
        print(f"[note {i}/{n}] {info['lyric']} midi={info['midi']} mel={info['melFrames']}f "
              f"{info['acousticSec']}s avail={m['availMB']}MB load={m['loadPct']}%", flush=True)
        if m["availMB"] < 250:
            raise MemoryError(f"可用物理内存 {m['availMB']}MB < 250MB，触发内存保护中止")

    t0 = time.time()
    try:
        r = eng.render(song, out_wav, on_progress=cb)
    except MemoryError as e:
        log["error"] = str(e)
        log["abortedReason"] = "内存保护中止"
        log["partialSeconds"] = round(time.time() - t0, 1)
        with open(os.path.join(out_dir, f"stage2_log_{tag}.json"), "w", encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, indent=2)
        print(json.dumps({k: log[k] for k in ("error", "partialSeconds", "mem")}, ensure_ascii=False))
        return 3
    except Exception as e:
        log["error"] = f"{type(e).__name__}: {str(e)[:600]}"
        log["partialSeconds"] = round(time.time() - t0, 1)
        log["noteTimings"] = per
        with open(os.path.join(out_dir, f"stage2_log_{tag}.json"), "w", encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, indent=2)
        print(f"[FAIL] {log['error']}", flush=True)
        return 5

    total = round(time.time() - t0, 2)
    log["renderSec"] = total
    log["ok"] = r["ok"]
    log["error"] = r["error"]
    log["report"] = r["report"]
    log["noteTimings"] = per
    log["mem"].append(mem())
    print(f"[render] ok={r['ok']} total={total}s err={r['error']}", flush=True)

    if r["ok"]:
        m = audio_metrics.analyze(out_wav, song)
        log["metrics"] = m
        print(json.dumps({k: m.get(k) for k in ("durationSec", "sampleRate", "peak", "peakDbFS",
                                                 "rmsDbFS", "crestDb", "clipCount", "clipping",
                                                 "silenceRatio", "f0", "pitch")},
                         ensure_ascii=False, default=float, indent=1), flush=True)
        for p in m.get("perNote", []):
            print(f"   note{p['note']} {p['lyric']} target={p['targetHz']}Hz "
                  f"measured={p.get('measuredHz')}Hz cents={p.get('cents')} present={p['present']}",
                  flush=True)
    log["finishedAt"] = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(os.path.join(out_dir, f"stage2_log_{tag}.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2, default=float)
    return 0 if r["ok"] else 4


if __name__ == "__main__":
    sys.exit(main(sys.argv))
