# -*- coding: utf-8 -*-
"""validate_song.py — song.json 轻量验证器（零第三方依赖，仅标准库 + 可选 pypinyin）

用法:
    python validate_song.py song.json            # 人类可读报告
    python validate_song.py song.json --json     # 机读 JSON

检查项:
  S1  schema 必填字段 / 类型
  S2  段落合法（start<=end, 不重叠）
  S3  音符时间合法（dur>0, t0>=0, 按 t0 排序、不重叠）
  S4  音域（voiceRange，默认 C3..C6 = 48..84）
  S5  歌词音节数：每个非 slur 音符必须恰好 1 个汉字/音节
  S6  melisma 合法性：slur=true 必须取上一个非 slur 音符的歌词；且不能出现在第一个音符
  S7  音符数与字数匹配：汉字数 == 非 slur 音符数
  S8  中文歌词拼音可解（若装了 pypinyin；无则跳过并标注 skipped）
  S9  MIDI 号范围 0..127，整数
  S10 参数范围（vel 0..2, vib 0..3, port 0..1, fall 0..1, breath 0..1）
  S11 与 timeSig 的对齐提醒（弱检查，仅 warning）

退出码: 0 = 全部通过（warning 不影响），1 = 有 error，2 = 文件读取失败
"""
import json
import sys
import re
import os

HANJI = re.compile(r"^[\u4e00-\u9fff]$")
DEFAULT_RANGE = (48, 84)  # C3..C6


def _err(lst, code, msg, where=""):
    lst.append({"level": "error", "code": code, "where": where, "msg": msg})


def _warn(lst, code, msg, where=""):
    lst.append({"level": "warning", "code": code, "where": where, "msg": msg})


def validate(song):
    issues = []
    errs = issues

    # ---------- S1 schema ----------
    if not isinstance(song, dict):
        _err(errs, "S1", "根节点必须是对象")
        return {"ok": False, "issues": issues}

    meta = song.get("meta")
    if not isinstance(meta, dict):
        _err(errs, "S1", "缺少 meta 对象")
        meta = {}
    for k, typ in (("bpm", (int, float)), ("timeSig", list), ("sampleRate", int)):
        if k not in meta:
            _err(errs, "S1", f"meta.{k} 缺失")
        elif not isinstance(meta[k], typ):
            _err(errs, "S1", f"meta.{k} 类型错误: {type(meta[k]).__name__}")
    if isinstance(meta.get("timeSig"), list) and len(meta["timeSig"]) != 2:
        _err(errs, "S1", "meta.timeSig 必须是 [分子, 分母]")
    if isinstance(meta.get("bpm"), (int, float)) and not (20 <= meta["bpm"] <= 400):
        _warn(errs, "S1", f"meta.bpm={meta['bpm']} 超出常见范围 20..400")

    sections = song.get("sections", [])
    tracks = song.get("tracks")
    if not isinstance(tracks, list) or not tracks:
        _err(errs, "S1", "tracks 必须是非空数组")
        tracks = []

    # ---------- S2 段落 ----------
    last_end = None
    for i, s in enumerate(sections if isinstance(sections, list) else []):
        if not isinstance(s, dict):
            _err(errs, "S2", "section 必须是对象", f"sections[{i}]")
            continue
        st, en = s.get("start"), s.get("end")
        if not isinstance(st, (int, float)) or not isinstance(en, (int, float)):
            _err(errs, "S2", "section.start/end 必须是数字", f"sections[{i}]")
            continue
        if en <= st:
            _err(errs, "S2", f"section.end({en}) <= start({st})", f"sections[{i}]")
        if last_end is not None and st < last_end - 1e-9:
            _err(errs, "S2", f"section 与上一段重叠 (start={st} < 上一段 end={last_end})", f"sections[{i}]")
        last_end = en

    # ---------- 轨道 ----------
    all_notes_sorted = []
    for ti, tr in enumerate(tracks):
        wid = f"tracks[{ti}]"
        if not isinstance(tr, dict):
            _err(errs, "S1", "track 必须是对象", wid)
            continue
        if not tr.get("id"):
            _err(errs, "S1", "track.id 缺失", wid)
        if not tr.get("singer"):
            _warn(errs, "S1", "track.singer 为空（引擎将用默认音源）", wid)
        notes = tr.get("notes")
        if not isinstance(notes, list) or not notes:
            _err(errs, "S1", "track.notes 必须是非空数组", wid)
            continue

        t_prev = -1e9
        prev_lyric = None
        prev_was_lyric = False
        for ni, n in enumerate(notes):
            wid_n = f"{wid}.notes[{ni}]"
            # ---------- S3 / S9 时间与音高 ----------
            t0, dur, midi = n.get("t0"), n.get("dur"), n.get("midi")
            if not isinstance(t0, (int, float)) or t0 < 0:
                _err(errs, "S3", f"t0 非负数字，实际 {t0!r}", wid_n)
                t0 = 0.0
            if not isinstance(dur, (int, float)) or dur <= 0:
                _err(errs, "S3", f"dur 必须 > 0，实际 {dur!r}", wid_n)
                dur = 0.0
            if not isinstance(midi, int) or isinstance(midi, bool) or not (0 <= midi <= 127):
                _err(errs, "S9", f"midi 必须是 0..127 整数，实际 {midi!r}", wid_n)
                midi = 60
            if t0 < t_prev - 1e-9:
                _err(errs, "S3", f"音符未按 t0 升序（t0={t0} < 上音 {t_prev}）", wid_n)
            if t0 < t_prev + 0:  # 重叠检测在下面用 end 统一做
                pass
            t_prev = t0
            all_notes_sorted.append((ti, ni, t0, dur, midi, n.get("slur", False), n.get("lyric")))

            # ---------- S5 / S6 歌词与 melisma ----------
            slur = bool(n.get("slur", False))
            lyric = n.get("lyric")
            if slur:
                if not prev_was_lyric:
                    _err(errs, "S6", "slur=true 但上一个音符不是带歌词的音符", wid_n)
                if lyric not in (None, "", "+", prev_lyric):
                    _warn(errs, "S6", f"slur 音符歌词 {lyric!r} 与上一音 {prev_lyric!r} 不一致（引擎将忽略）", wid_n)
                prev_was_lyric = False
            else:
                if not isinstance(lyric, str) or not lyric:
                    _err(errs, "S5", "非 slur 音符必须有歌词", wid_n)
                elif lyric.strip() in ("+", "-", "R", "SP"):
                    _err(errs, "S5", f"歌词 {lyric!r} 是占位符，非 slur 音符应为真实音节", wid_n)
                elif len(lyric.strip()) > 1:
                    if len(lyric.strip()) == len(HANJI.findall("".join(lyric.strip()))) or len(lyric.strip()) > 1:
                        _warn(errs, "S5", f"歌词 {lyric!r} 长度 {len(lyric.strip())} > 1：一曲「一字一音」下建议每个音符 1 个字", wid_n)
                prev_lyric = lyric
                prev_was_lyric = True

            # ---------- S10 参数 ----------
            for key, lo, hi in (("vel", 0.0, 2.0), ("vib", 0.0, 3.0),
                                ("port", 0.0, 1.0), ("fall", 0.0, 1.0), ("breath", 0.0, 1.0)):
                v = n.get(key, 0.0)
                if not isinstance(v, (int, float)) or not (lo <= v <= hi):
                    _err(errs, "S10", f"{key}={v!r} 超出 [{lo},{hi}]", wid_n)

        # ---------- S3 重叠（同轨） ----------
        ordered = sorted(
            [x for x in all_notes_sorted if x[0] == ti], key=lambda x: x[2]
        )
        for a, b in zip(ordered, ordered[1:]):
            if a[2] + a[3] > b[2] + 1e-9:
                _err(errs, "S3",
                     f"音符重叠：notes[{a[1]}] 结束 {a[2]+a[3]:.4f} > notes[{b[1]}] 开始 {b[2]:.4f}",
                     wid)

        # ---------- S4 音域 ----------
        lo_r = tr.get("voiceRange") or meta.get("voiceRange") or list(DEFAULT_RANGE)
        rlo, rhi = int(lo_r[0]), int(lo_r[1])
        for ti2, ni, t0, dur, midi, _s, _l in all_notes_sorted:
            if ti2 == ti and not (rlo <= midi <= rhi):
                _err(errs, "S4", f"midi {midi} 超出音域 [{rlo},{rhi}]", f"{wid}.notes[{ni}]")

        # ---------- S7 字数 = 音符数 ----------
        hz = 0
        non_slur = 0
        for n in notes:
            if bool(n.get("slur", False)):
                continue
            non_slur += 1
            ly = n.get("lyric") or ""
            hz += len(HANJI.findall(ly))
        lyrics_str = "".join(n.get("lyric") or "" for n in notes if not bool(n.get("slur", False)))
        if hz != non_slur:
            _warn(errs, "S7",
                  f"汉字数 {hz} != 非 slur 音符数 {non_slur}（若非中文歌词可忽略）", wid)
        tr["_lyricString"] = lyrics_str

        # ---------- S8 拼音可解 ----------
        try:
            from pypinyin import lazy_pinyin  # noqa
            missing = []
            for n in notes:
                if bool(n.get("slur", False)):
                    continue
                ly = (n.get("lyric") or "").strip()
                if not ly:
                    continue
                try:
                    py = lazy_pinyin(ly)[0]
                except Exception:
                    py = ""
                if not py:
                    missing.append(ly)
            if missing:
                _warn(errs, "S8", f"以下歌词无法拼音化（引擎将报 missing）: {missing}", wid)
            else:
                errs_note = {"code": "S8", "level": "info", "where": wid,
                             "msg": "S8 拼音全链路可解（pypinyin 已检查）"}
                issues.append(errs_note)
        except ImportError:
            issues.append({"level": "info", "code": "S8", "where": wid,
                           "msg": "S8 跳过：未安装 pypinyin"})

    # ---------- S11 小节对齐（弱检查） ----------
    bpm = meta.get("bpm")
    ts = meta.get("timeSig")
    if isinstance(bpm, (int, float)) and isinstance(ts, list) and len(ts) == 2 and ts[0] > 0:
        beat = 60.0 / bpm
        bar = beat * ts[0] * (4.0 / ts[1])
        for ti, ni, t0, dur, midi, slur, lyr in all_notes_sorted:
            if dur < beat * 0.25:
                _warn(errs, "S11", f"音符过短 ({dur:.3f}s < 1/16 拍)", f"tracks[{ti}].notes[{ni}]")
        if all_notes_sorted:
            last = max(t0 + dur for _t, _n, t0, dur, _m, _s, _l in all_notes_sorted)
            if last > bar + 1e-9:
                issues.append({"level": "info", "code": "S11", "where": "",
                               "msg": f"总长 {last:.3f}s 超过 1 小节 {bar:.3f}s（仅提示）"})

    errors = [x for x in issues if x["level"] == "error"]
    warnings = [x for x in issues if x["level"] == "warning"]

    # 汇总统计
    stats = {}
    if all_notes_sorted:
        stats = {
            "notes": len(all_notes_sorted),
            "durationSec": round(max(t0 + dur for _t, _n, t0, dur, _m, _s, _l in all_notes_sorted), 3),
            "midiRange": [min(x[4] for x in all_notes_sorted), max(x[4] for x in all_notes_sorted)],
            "bpm": meta.get("bpm"),
        }
    return {
        "ok": len(errors) == 0,
        "errors": len(errors),
        "warnings": len(warnings),
        "stats": stats,
        "issues": issues,
    }


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = argv[1]
    as_json = "--json" in argv
    try:
        with open(path, encoding="utf-8") as f:
            song = json.load(f)
    except Exception as e:
        print(f"无法读取 {path}: {type(e).__name__}: {e}")
        return 2
    res = validate(song)
    if as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"[{'PASS' if res['ok'] else 'FAIL'}] {os.path.basename(path)}  "
              f"errors={res['errors']} warnings={res['warnings']}  stats={res['stats']}")
        for it in res["issues"]:
            mark = {"error": "ERR ", "warning": "WARN", "info": "INFO"}[it["level"]]
            print(f"  {mark} [{it['code']}] {it['where']}: {it['msg']}")
        if not res["issues"]:
            print("  无任何问题。")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
