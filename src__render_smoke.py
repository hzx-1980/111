# -*- coding: utf-8 -*-
"""render_smoke.py — 一条命令跑通：song.json -> 验证 -> MIDI -> 音素 -> 引擎 -> 指标

用法:
  python render_smoke.py                 # 默认 steps=40，完整 5 音符短片段
  python render_smoke.py --steps 8
  python render_smoke.py --maxnotes 2    # 2 音符冒烟

退出码: 0 成功，非 0 失败（错误信息写入 stdout JSON 与 out/render_smoke_<tag>.json）
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)


def main(argv):
    def arg(k, d):
        if k not in argv:
            return d
        i = argv.index(k)
        return type(d)(argv[i + 1]) if i + 1 < len(argv) and not argv[i + 1].startswith("--") else d
    steps = arg("--steps", 40)
    maxnotes = arg("--maxnotes", 0)
    tag = arg("--tag", "steps%d" % steps)
    py = sys.executable
    song = os.path.join(HERE, "song.json")
    out = os.path.join(ROOT, "out")
    os.makedirs(out, exist_ok=True)
    manifest = {"song": song, "steps": steps, "maxnotes": maxnotes, "tag": tag, "stages": {}}

    # 1) 验证
    r = subprocess.run([py, os.path.join(HERE, "validate_song.py"), song, "--json"],
                       capture_output=True, text=True, encoding="utf-8")
    v = json.loads(r.stdout)
    manifest["stages"]["validate"] = {"exit": r.returncode, "ok": v["ok"],
                                      "errors": v["errors"], "warnings": v["warnings"],
                                      "stats": v.get("stats")}
    if not v["ok"]:
        print(json.dumps(manifest, ensure_ascii=False, indent=1))
        return 1

    # 2) MIDI
    midi = os.path.join(out, "smoke.mid")
    r = subprocess.run([py, os.path.join(HERE, "song2midi.py"), song, midi],
                       capture_output=True, text=True, encoding="utf-8")
    manifest["stages"]["midi"] = {"exit": r.returncode, "path": midi,
                                  "bytes": os.path.getsize(midi) if os.path.exists(midi) else 0,
                                  "stdout": r.stdout.strip()}
    # 3) USTX（给 OpenUtau 的草稿）
    ustx = os.path.join(out, "smoke.ustx")
    r = subprocess.run([py, os.path.join(HERE, "song2ustx.py"), song, ustx],
                       capture_output=True, text=True, encoding="utf-8")
    manifest["stages"]["ustx"] = {"exit": r.returncode, "path": ustx,
                                  "bytes": os.path.getsize(ustx) if os.path.exists(ustx) else 0}
    # 4) 音素
    r = subprocess.run([py, os.path.join(HERE, "phonemize.py"), song],
                       capture_output=True, text=True, encoding="utf-8")
    manifest["stages"]["phonemize"] = {"exit": r.returncode, "stdout": r.stdout.strip()[-1500:]}
    if "missing=0" not in r.stdout:
        manifest["error"] = "音素化存在缺失"
        print(json.dumps(manifest, ensure_ascii=False, indent=1))
        return 2

    # 5) 引擎
    args = [py, os.path.join(HERE, "run_stage2_test.py"), "--steps", str(steps), "--tag", tag]
    if maxnotes:
        args += ["--maxnotes", str(maxnotes)]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    manifest["stages"]["render"] = {"exit": r.returncode,
                                    "stdout_tail": r.stdout.strip()[-2500:]}
    log = os.path.join(out, "stage2_log_%s.json" % tag)
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            d = json.load(f)
        manifest["result"] = {"ok": d.get("ok"), "wav": d.get("wav"),
                              "renderSec": d.get("renderSec"), "error": d.get("error"),
                              "metrics": {k: d.get("metrics", {}).get(k) for k in
                                          ("durationSec", "sampleRate", "peak", "rmsDbFS",
                                           "clipCount", "clipping", "silenceRatio", "f0", "pitch")}}
    manifest["ok"] = r.returncode == 0
    with open(os.path.join(out, "render_smoke_%s.json" % tag), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2, default=float)
    print(json.dumps({k: manifest.get(k) for k in ("ok", "stages", "result")},
                     ensure_ascii=False, indent=1, default=float)[-2500:])
    return 0 if manifest["ok"] else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv))
