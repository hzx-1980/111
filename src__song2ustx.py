# -*- coding: utf-8 -*-
"""song2ustx.py — song.json -> OpenUtau USTX（YAML）工程草稿（零第三方依赖，手写 YAML 文本）

用途：把 song.json 交给 OpenUtau（图形界面）核对 / 手动试听，作为 DiffSinger 宿主的前置产物。
注意：
  * 本脚本只做「结构映射」，OpenUtau 的实际加载结果【未经实测】（本机无 OpenUtau）。
  * USTX 的 tone 字段按 OpenUtau 0.1 规范写作 "C4" 形式、tick 基于 480 PPQ。
用法:
  python song2ustx.py song.json out.ustx [--singer "Qixuan"] [--singer-dir "E:/path/to/voicebank"]
"""
import json
import sys

PPQ = 480
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def midi_name(m):
    return f"{NOTE_NAMES[m % 12]}{m // 12 - 1}"


def build(song, singer="Qixuan v2.7.0", singer_dir=""):
    meta = song["meta"]
    bpm = float(meta["bpm"])
    ts = meta.get("timeSig", [4, 4])
    artist = meta.get("creator", "unknown")
    title = meta.get("title", "untitled")

    parts = []
    all_notes = []
    for ti, tr in enumerate(song.get("tracks", [])):
        notes = sorted(tr.get("notes", []), key=lambda n: n["t0"])
        for n in notes:
            pos = int(round(n["t0"] * bpm / 60.0 * PPQ))
            dur = int(round(n["dur"] * bpm / 60.0 * PPQ))
            all_notes.append(pos + dur)
            lyr = (n.get("lyric") or "").strip()
            if n.get("slur"):
                if lyr in ("", "+"):
                    parts.append(
                        f"      - position: {pos}\n        duration: {dur}\n        tone: {midi_name(n['midi'])}\n        lyric: +"
                    )
                    continue
            parts.append(
                f"      - position: {pos}\n"
                f"        duration: {dur}\n"
                f"        tone: {midi_name(n['midi'])}\n"
                f"        lyric: {json.dumps(lyr, ensure_ascii=False)}"
            )
    end_tick = max(all_notes) if all_notes else PPQ

    singer_obj = f"- name: {json.dumps(singer, ensure_ascii=False)}\n      id: 1"
    if singer_dir:
        singer_obj = f"- name: {json.dumps(singer, ensure_ascii=False)}\n      id: 1\n      location: {json.dumps(singer_dir)}"

    yaml = f"""ustx-version: 0.6.1
resolution: {PPQ}
name: {json.dumps(title, ensure_ascii=False)}
comment: exported by song2midi/song2ustx from song.json
output_dir: ""
cloud_project_id: ""
expressions:
  - name: "pitch deviation"
    abbr: pitd
    type: cur
    min: -1200
    max: 1200
    default_value: 0
    is_flag: false
    flag: ""
  - name: "breathiness"
    abbr: bre
    type: cur
    min: 0
    max: 100
    default_value: 0
    is_flag: false
    flag: ""
time_signatures:
  - bar_position: 0
    beat_per_bar: {ts[0]}
    beat_unit: {ts[1]}
tempos:
  - position: 0
    bpm: {bpm}
tracks:
  - name: "vocal"
    track_color: "ff7bac"
    mute: false
    solo: false
    volume: 0.8
    pan: 0.0
    singers:
      {singer_obj}
    phonemizer: "OpenUtau.Core.DiffSinger.DiffSingerChinesePhonemizer"
    renderer: "DiffSinger"
    renderer_options: {{}}
voice_parts:
  - name: "{title}"
    track_no: 0
    position: 0
    comment: "from song.json"
    mute: false
    solo: false
    notes:
{"".join(p + chr(10) for p in parts).rstrip(chr(10))}
voice_colors:
  - ""
"""
    return yaml


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        song = json.load(f)
    singer = "Qixuan v2.7.0"
    singer_dir = ""
    if "--singer" in argv:
        singer = argv[argv.index("--singer") + 1]
    if "--singer-dir" in argv:
        singer_dir = argv[argv.index("--singer-dir") + 1]
    yaml = build(song, singer, singer_dir)
    with open(argv[2], "w", encoding="utf-8") as f:
        f.write(yaml)
    print(f"WROTE {argv[2]}  {len(yaml)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
