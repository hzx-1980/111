# -*- coding: utf-8 -*-
"""verify_song_json.py — song.json 的「控制变量」自检：用合成信号证明每个校验项真的会报错

对 validate_song.py 的 6 类规则各造一个反例 + 1 个正例，检查 validator 的判定是否符合预期。
输出 out/validator_selftest.json
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import validate_song as V  # noqa: E402


def base():
    with open(os.path.join(HERE, "song.json"), encoding="utf-8") as f:
        return json.load(f)


def codes(res, level="error"):
    return [i["code"] for i in res["issues"] if i["level"] == level]


cases = []


def add(name, mutate, expect_ok, expect_code=None):
    s = base()
    mutate(s)
    r = V.validate(copy.deepcopy(s))
    got = codes(r)
    ok = (r["ok"] == expect_ok) and (expect_code is None or (expect_code in got) == (not expect_ok))
    cases.append({"case": name, "expectOk": expect_ok, "gotOk": r["ok"],
                  "errorCodes": got, "pass": bool(ok)})


add("baseline 正常", lambda s: None, True)
add("重叠音符", lambda s: s["tracks"][0]["notes"][1].update({"t0": 0.5}), False, "S3")
add("dur<=0", lambda s: s["tracks"][0]["notes"][0].update({"dur": 0}), False, "S3")
add("超音域", lambda s: s["tracks"][0]["notes"][0].update({"midi": 100}), False, "S4")
add("slur 出现在首音符", lambda s: s["tracks"][0]["notes"][0].update({"slur": True}), False, "S6")
add("参数越界 vib=5", lambda s: s["tracks"][0]["notes"][0].update({"vib": 5}), False, "S10")
add("段落重叠", lambda s: s.update({"sections": [{"id": "a", "start": 0, "end": 2},
                                              {"id": "b", "start": 1, "end": 3}]}), False, "S2")
add("歌词缺失", lambda s: s["tracks"][0]["notes"][2].update({"lyric": ""}), False, "S5")
add("melisma 合法", lambda s: s["tracks"][0]["notes"][2].update({"slur": True, "lyric": "+"}), True)

res = {"cases": cases, "allPass": all(c["pass"] for c in cases)}
os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
with open(os.path.join(ROOT, "out", "validator_selftest.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
for c in cases:
    print(("PASS " if c["pass"] else "FAIL ") + c["case"], "->", c["errorCodes"])
print("ALL_PASS" if res["allPass"] else "SOME_FAILED")
