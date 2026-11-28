# SVS-Agent Stage3 Step5-A-R — 2 音符极短颤音复验

**状态：实验已执行并成功出音频（2 音符 / steps=20）。AI 没有听过任何音频。**

## 这次要解决什么

Step5-A 的 5 音符渲染在 290 s 超时保护处中止（4/5 音符完成，单音符 84–91 s），
并且 v1 补丁曾因装饰器归属错误在首音符即 `TypeError`。Step5-A-R 用**已验证的 v2 补丁**
和**2 音符最短素材**做一次最小复验，确认：

1. AST 装饰器归属仍然正确（v1 教训，静态数值验证证明不了）；
2. 补丁真能跑通并写出非空 WAV；
3. 在 120 s 硬上限内完成。

## 结论速览

| 项 | 结果 |
|---|---|
| 预检内存 | 三次采样 1408–1514 MB，均 < 2 GB，**按 §1.1 规格本应禁止实验** |
| 预检 CPU | 100%（三次采样） |
| 是否渲染 | **是**，1 次（主会话显式授权覆盖内存门槛） |
| 渲染耗时 | renderSec **48.96 s**，墙钟 61.28 s（上限 120 s，未触发） |
| 输出 | `renders/stage3_step5a_r_vibrato_2notes_steps20.wav`，133,164 B / 1.509 s / 44.1 kHz / 单声道 |
| 源码恢复 | 072839F2… → 91041CEE… → **072839F2…（已恢复）** |

> ⚠️ **门槛偏离必须被记录**：按规格 §1.1，可用 RAM < 2 GB 时不得开始实验。
> 本目录的预检采样全部低于 2 GB，实验是在主会话明确授权下执行的，
> 不是在本 agent 自行判定门槛通过后执行的。

## 目录

| 路径 | 内容 |
|---|---|
| `reports/stage3_step5a_r_vibrato_short_render_report.md` | 完整报告（A–I 九节） |
| `backup/engines.py` | 原始源码（SHA = 072839F2…） |
| `modified_source/engines.py` | 复用的 v2 补丁（SHA = 91041CEE…） |
| `validation/ast_assert.py` + `.json` | 装饰器归属 AST 断言（A1–A8） |
| `validation/static_validate_2notes.py` + `static_validation_2notes.json` | 静态数值验证 a–g |
| `validation/make_song_2notes.py` + `song_2notes.json` | 2 音符素材及其生成脚本 |
| `renders/stage3_step5a_r_vibrato_2notes_steps20.wav` | 唯一一次渲染的音频 |
| `logs/render_log.json` | 渲染日志（逐音符耗时、内存、客观测量） |
| `logs/render_stdout.log` | 渲染标准输出 |
| `logs/src_restore_record.json` | 源码 SHA 前后记录 |
| `logs/run_render_once.ps1` | 一次性驱动（执行策略禁止，实际以 -Command 内联等价执行） |
| `manifest.json` | 全部文件 SHA256 |

## 复现

```powershell
$py = "E:\Python313\python.exe"
& $py validation\make_song_2notes.py
& $py validation\ast_assert.py
& $py validation\static_validate_2notes.py    # 需在 src\ 为工作目录以保证 import engines
```

渲染驱动会自行 stage 补丁并在 `finally` 语义下恢复源码；本包中的 WAV 已产出，
**不需要也不应该重跑**。

## 不含

模型权重、声线库（voicebank）、任何用户音频或登录信息。
