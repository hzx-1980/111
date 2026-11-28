# -*- coding: utf-8 -*-
"""check_routes.py — 第二/三步路线核查（只读、离线、不安装任何东西）

A. Qixuan DiffSinger：CPU SIMD、ORT 能力、会话创建、图结构陷阱、步数-耗时、内存
B. Cantor：可执行文件、Rust/MSVC/SDK、oto.ini 声库（深度受限只读扫描）
C. OpenUtau：是否安装
输出 out/route_check.json
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)


class PMC(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


def rss_mb():
    class PROCESSENTRY32(ctypes.Structure):
        _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                    ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)), ("th32ModuleID", wt.DWORD),
                    ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                    ("szExeFile", ctypes.c_char * 260)]
    k32 = ctypes.windll.kernel32
    snap = k32.CreateToolhelp32Snapshot(2, 0)
    pe = PROCESSENTRY32()
    pe.dwSize = ctypes.sizeof(PROCESSENTRY32)
    ws = 0
    mypid = k32.GetCurrentProcessId()
    if snap and snap != ctypes.c_void_p(-1).value:
        ok = k32.Process32First(snap, ctypes.byref(pe))
        while ok:
            if pe.th32ProcessID == mypid:
                h = k32.OpenProcess(0x0400 | 0x0010, False, mypid)
                if h:
                    pmc = PMC()
                    pmc.cb = ctypes.sizeof(PMC)
                    if ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
                        ws = int(pmc.WorkingSetSize / 1048576)
                        peak = int(pmc.PeakWorkingSetSize / 1048576)
                    else:
                        peak = -1
                    k32.CloseHandle(h)
                else:
                    peak = -1
                break
            ok = k32.Process32Next(snap, ctypes.byref(pe))
        k32.CloseHandle(snap)
    else:
        return {"workingSetMB": -1, "peakWorkingSetMB": -1}
    return {"workingSetMB": ws, "peakWorkingSetMB": peak}


def cpu_features():
    import numpy as np
    import onnxruntime as ort
    feats = {"numpy": np.__version__, "onnxruntime": ort.__version__,
             "providers": ort.get_available_providers()}
    try:
        from numpy._core._multiarray_umath import __cpu_features__ as f
        for k in ("SSE42", "AVX", "AVX2", "FMA3", "F16C", "AVX512F"):
            feats[k] = bool(f.get(k, False))
    except Exception as e:
        feats["error"] = str(e)
    import platform
    feats["processor"] = platform.processor()
    return feats


def check_qixuan(steps_list):
    import numpy as np
    import engines
    res = {"cpu": cpu_features()}
    t0 = time.time()
    so, sa, sv = engines._make_sessions(3)
    res["sessionCreateSec"] = round(time.time() - t0, 2)
    res["rssAfterLoad"] = rss_mb()

    tokens = [29, 86, 66, 10]
    F = 130
    feed = {
        "tokens": np.array([tokens], np.int64),
        "languages": np.array([[3] * 4], np.int64),
        "durations": np.array([[32, 32, 33, 33]], np.int64),
        "f0": np.full((1, F), 392.0, np.float32),
        "breathiness": np.zeros((1, F), np.float32),
        "voicing": np.ones((1, F), np.float32),
        "gender": np.zeros((1, F), np.float32),
        "velocity": np.ones((1, F), np.float32),
        "depth": np.array(0.6, np.float32),
        "steps": np.array(4, np.int64),
    }
    mel = sa.run(["mel"], feed)[0]
    res["trap"] = {"tokens": 4, "condF": F, "melFrames": int(mel.shape[1]),
                   "expectedIfCorrect": F}

    song = json.load(open(os.path.join(HERE, "song.json"), encoding="utf-8"))
    curve = []
    for st in steps_list:
        e = engines.DiffSingerEngine(steps=st, threads=3)
        e.sa, e.sv = sa, sv
        e.tail_trim = True
        t = time.time()
        r = e.render(song, os.path.join(OUT, "route_steps%d.wav" % st))
        dt = time.time() - t
        curve.append({"steps": st, "ok": r["ok"], "totalSec": round(dt, 2),
                      "audioSec": r["durationSec"],
                      "realtimeFactor": round(dt / max(r["durationSec"], 1e-6), 1),
                      "vocoderSec": r["report"].get("vocoderSec"),
                      "rss": rss_mb()})
        print("steps", st, curve[-1], flush=True)
    res["stepsCurve"] = curve
    res["rssFinal"] = rss_mb()
    return res


def _walk_oto(root, maxdepth=3, cap=20):
    hits = []
    if not os.path.isdir(root):
        return hits
    base_len = len(root)
    for dirpath, dirnames, filenames in os.walk(root):
        if dirpath[base_len:].count(os.sep) >= maxdepth:
            dirnames[:] = []
        if any(fn.lower() == "oto.ini" for fn in filenames):
            hits.append(dirpath)
        if len(hits) >= cap:
            break
    return hits


def check_cantor():
    exe = os.environ.get("CANTOR_BIN") or shutil.which("cantor")
    res = {"cantorBinary": exe, "cargo": shutil.which("cargo"), "rustc": shutil.which("rustc"),
           "link": shutil.which("link"), "cl": shutil.which("cl"),
           "windowsSdk": os.path.isdir(os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                                                    "Windows Kits", "10", "Include")),
           "msvc": os.path.isdir(r"C:\Program Files\Microsoft Visual Studio") or
           os.path.isdir(os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                                      "Microsoft Visual Studio"))}
    hits = []
    for root in ["E:" + os.sep + "svs", os.path.join(os.path.expanduser("~"), "Documents"),
                 os.path.join(os.path.expanduser("~"), "Downloads"), "D:" + os.sep]:
        hits.extend(_walk_oto(root))
    res["otoIniDirs"] = hits[:20]
    return res


def check_openutau():
    hits = []
    bases = [os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
             os.path.join(os.path.expanduser("~"), "AppData", "Local", "Programs"),
             os.path.join(os.path.expanduser("~"), "AppData", "Roaming")]
    for base in bases:
        if not base or not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            low = name.lower()
            if "openutau" in low or low.startswith("utau"):
                hits.append(os.path.join(base, name))
    return {"openUtauDirs": hits, "dotnet": shutil.which("dotnet")}


if __name__ == "__main__":
    steps = [int(x) for x in sys.argv[1:]] or [8, 20, 40]
    out = {"startedAt": time.strftime("%Y-%m-%d %H:%M:%S")}
    print("[A] Qixuan ...", flush=True)
    out["qixuan"] = check_qixuan(steps)
    print("[B] Cantor ...", flush=True)
    out["cantor"] = check_cantor()
    print("[C] OpenUtau ...", flush=True)
    out["openutau"] = check_openutau()
    out["finishedAt"] = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(os.path.join(OUT, "route_check.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({"qixuan": {k: v for k, v in out["qixuan"].items() if k != "stepsCurve"},
                      "cantor": out["cantor"], "openutau": out["openutau"]},
                     ensure_ascii=False, indent=1)[:4000])
