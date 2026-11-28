# -*- coding: utf-8 -*-
"""phonemize.py — song.json 的歌词 -> 拼音 -> Qixuan DiffSinger 音素（+ID），纯标准库 YAML 解析

读（只读，不修改）：
  E:\\svs\\qixuan\\Qixuan_v2.7.0_DiffSinger_OpenUtau\\dsdur\\dsdict-zh.yaml   (grapheme -> phonemes)
  E:\\svs\\qixuan\\Qixuan_v2.7.0_DiffSinger_OpenUtau\\0101_qixuan_muon1_acoustic.phonemes.json (symbol -> id)
  E:\\svs\\qixuan\\Qixuan_v2.7.0_DiffSinger_OpenUtau\\0101_qixuan_muon1_acoustic.languages.json

说明：本机 python 环境没有 PyYAML（未安装，遵守「不装新包」），因此这里用一个只支持
`- grapheme: X` / `  phonemes:` / `  - Y` 这种固定形状的极简解析器，足够覆盖 dsdict-zh.yaml。
"""
import json
import os
import re

VB_ROOT = r"E:\svs\qixuan\Qixuan_v2.7.0_DiffSinger_OpenUtau"
DSDICT_ZH = os.path.join(VB_ROOT, "dsdur", "dsdict-zh.yaml")
PHONEMES_JSON = os.path.join(VB_ROOT, "0101_qixuan_muon1_acoustic.phonemes.json")
LANGUAGES_JSON = os.path.join(VB_ROOT, "0101_qixuan_muon1_acoustic.languages.json")

_cache = {}


def _load_minimal_dsdict(path=DSDICT_ZH):
    entry = {}
    cur = None
    started = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.rstrip("\n")
            if not started:
                if s.strip() == "entries:":
                    started = True
                continue
            if s.startswith("- grapheme:"):
                g = s.split(":", 1)[1].strip()
                g = g.strip('"').strip("'")
                cur = g if (g.isascii() and g.isalpha()) else None
                if cur:
                    entry[cur] = []
            elif cur and s.strip().startswith("- ") and not s.startswith("- grapheme"):
                entry[cur].append(s.strip()[2:].strip())
    return entry


def load():
    """返回 dict: dict(entry=..., phon=..., langs=...) （进程内缓存）"""
    if "d" in _cache:
        return _cache["d"]
    if not os.path.isfile(DSDICT_ZH):
        raise FileNotFoundError(DSDICT_ZH)
    entry = _load_minimal_dsdict()
    with open(PHONEMES_JSON, encoding="utf-8") as f:
        phon = json.load(f)
    with open(LANGUAGES_JSON, encoding="utf-8") as f:
        langs = json.load(f)
    _cache["d"] = {"entry": entry, "phon": phon, "langs": langs}
    return _cache["d"]


PUNCT = re.compile(r"^[\s，。！？、,.!?;:：；“”\"'（）()《》…—-]+$")


def pinyin_of(lyric):
    """单字 -> 拼音（无调，ü -> v）。优先 pypinyin，缺失时退回固定表。"""
    lyric = (lyric or "").strip()
    if not lyric:
        return None
    if len(lyric) > 1:
        lyric = lyric[0]
    try:
        from pypinyin import lazy_pinyin
        py = lazy_pinyin(lyric)[0]
        if py:
            return py
    except ImportError:
        pass
    return FALLBACK.get(lyric)


FALLBACK = {"面": "mian", "包": "bao", "会": "hui", "有": "you", "的": "de"}


def syllable(lyric):
    """返回 dict(pinyin, phonemes[list], ids[list], missing)"""
    d = load()
    py = pinyin_of(lyric)
    if py is None:
        return {"lyric": lyric, "pinyin": None, "phonemes": [], "ids": [], "missing": [lyric]}
    ph = d["entry"].get(py)
    if not ph:
        return {"lyric": lyric, "pinyin": py, "phonemes": [], "ids": [], "missing": [f"{lyric}({py})"]}
    ids = [d["phon"].get(p) for p in ph]
    miss = [p for p, i in zip(ph, ids) if i is None]
    return {"lyric": lyric, "pinyin": py, "phonemes": ph,
            "ids": [i if i is not None else d["phon"]["AP"] for i in ids], "missing": miss}


def song_syllables(song):
    """整个 song.json 的每个非 slur 音符：[(track_idx, note_idx, note, syllable_dict)]"""
    out = []
    for ti, tr in enumerate(song.get("tracks", [])):
        for ni, n in enumerate(tr.get("notes", [])):
            if n.get("slur"):
                continue
            out.append((ti, ni, n, syllable(n.get("lyric"))))
    return out


if __name__ == "__main__":
    import sys
    song_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "song.json")
    with open(song_path, encoding="utf-8") as f:
        song = json.load(f)
    d = load()
    print(f"dsdict entries={len(d['entry'])}  phoneme symbols={len(d['phon'])}  languages={d['langs']}")
    miss = 0
    for ti, ni, n, s in song_syllables(song):
        tag = "OK " if not s["missing"] else "MISS"
        if s["missing"]:
            miss += 1
        print(f"  {tag} #{ni+1} {n['lyric']}  midi={n['midi']}  {n['t0']:.2f}s  "
              f"{s['pinyin']}  {s['phonemes']} -> {s['ids']}")
    print(f"missing={miss}")
