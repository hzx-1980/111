# -*- coding: utf-8 -*-
"""song2midi.py — song.json -> 标准 MIDI 文件（零第三方依赖，手写 SMF 字节流）

用法:
    python song2midi.py song.json out.mid [--mode absolute|overlap]
        --mode absolute  (默认) 每个音符写到下一个音符起点为止（MIDI 无法表达重叠），最常用
        --mode overlap   音符时长 = song.json 的 dur，允许负位移（NOTE ON/OFF 交错）
    python song2midi.py song.json --dump   (不写文件，仅打印事件表，便于核对)

输出: SMF format 1（1 条 tempo map + 每条 track 一个 MTrk），PPQ=480，默认 velocity=96。
歌词以 Lyric meta 事件（0xFF 0x05）随音符写入，方便在 DAW/OpenUtau 里核对「一字一音」。
"""
import json
import struct
import sys

PPQ = 480


def ticks(sec, bpm):
    return sec * bpm / 60.0 * PPQ


def _vlq(n):
    """MIDI variable-length quantity。"""
    if n < 0:
        raise ValueError("负 delta")
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def _meta(typ, data):
    return b"\xff" + bytes([typ]) + _vlq(len(data)) + data


class Track:
    def __init__(self):
        self.events = []  # (tick, order, bytes)

    def add(self, tick, order, payload):
        self.events.append((int(round(tick)), order, payload))

    def encode(self):
        self.events.sort(key=lambda e: (e[0], e[1]))
        out = bytearray()
        last = 0
        for t, _o, payload in self.events:
            out += _vlq(t - last)
            out += payload
            last = t
        out += _vlq(0) + _meta(0x2F, b"")  # End of Track
        return b"MTrk" + struct.pack(">I", len(out)) + bytes(out)


def build(song, mode="absolute"):
    meta = song.get("meta", {})
    bpm = float(meta.get("bpm", 120))
    ts = meta.get("timeSig", [4, 4])

    tempo_trk = Track()
    tempo_trk.add(0, 0, _meta(0x03, meta.get("title", "song").encode("utf-8")))
    us = int(round(60_000_000 / bpm))
    tempo_trk.add(0, 1, _meta(0x51, us.to_bytes(3, "big")))
    tempo_trk.add(0, 2, _meta(0x58, bytes([ts[0], 2 ** (ts[1].bit_length() - 1)])))
    tempo_trk.add(0, 3, _meta(0x59, bytes([0, 0])))  # 默认 C 大调

    trks = [tempo_trk]
    summary = []
    for ti, tr in enumerate(song.get("tracks", [])):
        mt = Track()
        name = tr.get("name") or tr.get("id") or f"track{ti}"
        mt.add(0, 0, _meta(0x03, name.encode("utf-8")))
        mt.add(0, 1, _meta(0x04, (tr.get("singer") or "").encode("utf-8")))
        ch = 0  # 全部放 channel 1
        notes = sorted(tr.get("notes", []), key=lambda n: n["t0"])
        ev = []
        for i, n in enumerate(notes):
            t0 = ticks(n["t0"], bpm)
            dur = ticks(n["dur"], bpm)
            if mode == "absolute" and i + 1 < len(notes):
                end = min(t0 + dur, ticks(notes[i + 1]["t0"], bpm))
                if end <= t0:  # 下一音起点与当前同点 → 至少给 1 tick
                    end = t0 + max(1, int(round(dur)))
            else:
                end = t0 + dur
            ev.append((t0, 0, i, n, end))
        # 先全部 NOTE OFF，再 NOTE ON（同一 tick 上避免卡音）
        for t0, _k, i, n, end in ev:
            mt.add(end, 10 + i, bytes([0x80 | ch, n["midi"], 0]))
        for t0, _k, i, n, end in ev:
            vel = max(1, min(127, int(round(96 * float(n.get("vel", 1.0) or 1.0)))))
            mt.add(t0, 20 + i, bytes([0x90 | ch, n["midi"], vel]))
            lyr = n.get("lyric") or ""
            if lyr:
                mt.add(t0, 30 + i, _meta(0x05, lyr.encode("utf-8")))
        trks.append(mt)
        summary.append({"track": name, "notes": len(notes),
                        "endTick": int(round(max(ticks(n["t0"] + n["dur"], bpm) for n in notes)))})

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(trks), PPQ)
    return header + b"".join(t.encode() for t in trks), summary


def dump(song, mode="absolute"):
    bpm = float(song["meta"]["bpm"])
    for tr in song["tracks"]:
        print(f"--- track {tr.get('id')} (bpm={bpm}, PPQ={PPQ}) ---")
        print(f"{'#':>2} {'tick':>6} {'sec':>7} {'dur_t':>6} {'midi':>5} {'note':>4}  lyric")
        names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        for i, n in enumerate(tr["notes"]):
            t = ticks(n["t0"], bpm)
            d = ticks(n["dur"], bpm)
            nm = f"{names[n['midi'] % 12]}{n['midi'] // 12 - 1}"
            print(f"{i+1:>2} {round(t):>6} {n['t0']:>7.3f} {round(d):>6} {n['midi']:>5} {nm:>4}  {n.get('lyric','')}")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        song = json.load(f)
    mode = "absolute"
    if "--mode" in argv:
        mode = argv[argv.index("--mode") + 1]
    if "--dump" in argv:
        dump(song, mode)
        return 0
    if len(argv) < 3:
        print("需要输出路径")
        return 2
    data, summary = build(song, mode)
    with open(argv[2], "wb") as f:
        f.write(data)
    print(f"WROTE {argv[2]}  {len(data)} bytes  tracks={1+len(summary)}  mode={mode}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
