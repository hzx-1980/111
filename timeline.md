# 项目时间线

> 时间均为本机时区（Asia/Shanghai）。仅记录有实际产出的节点。

## 2026-11-22 起：起点

- 用 Python + Pillow 生成两张自绘图像（自我形象、用户形象）—— 与本项目无关，属于同期上下文
- 使用 Breeze TTS 尝试「念白 + 伴奏」路径，失败（念白不是唱）
- 尝试用 STFT 声码器把 TTS 覆写到旋律上，失败（字听不清）
- 决定转向真 SVS

## 2026-11-27：Stage 1–2

| 时间 | 事件 |
|---|---|
| 21:40 | Stage 1 调研报告完成（1311 行）：Cantor 是 Rust 完整 SVS 工作站但需自建；OpenUtau 无 CLI |
| 22:03 | 补建 `song.json`（5 音符测试用例：面包会有的） |
| 22:04 | `validate_song.py` / `song2midi.py` 完成 |
| 22:05 | `phonemize.py` / `song2ustx.py` 完成 |
| 22:51 | `engines.py` 完成（核心引擎） |
| 23:02 | **首次短片段渲染成功**：3.75 s，steps=40，94.55 s，音高 5/5 命中 ≤3.1 cents |
| 23:04 | Stage 2 报告完成（416 行） |

## 2026-11-27 晚：Stage 3-1 诊断

| 时间 | 事件 |
|---|---|
| 23:41 | `wav_audit.py`：三份音频的电平/频谱/过零率审计 |
| 23:42 | `deep_dive.py`：逐帧谐波分析，发现 12.9% 能量不在谐波上 |
| 23:44 | 假设检验：交叉淡化未生效、DC、包络凹陷 |
| 23:46 | 生成 3 个等响度候选 WAV（A/B/C） |
| 23:50 | **诊断报告 `audio_diagnosis.md` 完成（354 行）** |

## 2026-11-28：Stage 3-2 修复

| 时间 | 事件 |
|---|---|
| 00:23 | 备份建立（`stage3_step2_backup`、`_backup_2`） |
| 00:32 | 修改 `engines.py`（24190 B → 29772 B）：电平管理 + 交叉淡化 + ceil 取整 |
| 00:35 | **受控渲染完成**：steps=20，111.42 s |
| 00:37 | 修复后指标：Peak −1.00 dBFS、RMS −6.72 dBFS、DC 0、近削波 0 |
| 00:41 | `step2_report.md` 完成（267 行），如实记录「交界淡化无效」 |
| 01:06–01:07 | 主会话补齐 `boundary_diagnostics.json` 与 `简洁总结.md` |

## 2026-11-28：Stage 3-3 诊断

| 时间 | 事件 |
|---|---|
| 01:56 | `manifest_current.json` + `structure_checks.json` |
| 01:58 | **静态诊断报告完成（602 行）**：提出 `durations` 单位疑点、条件输入造假 |
| 01:59 | README + manifest |
| 02:00 | 审查包 ZIP（185.8 KB） |

## 2026-11-28：Stage 3-4 零渲染验证

| 时间 | 事件 |
|---|---|
| —— | 后台 agent 两次运行**均未落盘**，由主会话重新执行 |
| —— | **E0 完成**：确认 `sum(durations) ≡ slot`、辅音硬编码 5 帧 |
| —— | **E2 完成**：音素表与声线库同源，149/120/29 共用 |
| —— | **E3 完成**：`_f0_from_notes` 是死代码、f0 常数方波无颤音 |
| —— | **E1 跳过**：可用内存 1.47 GB < 1.5 GB 门槛 |
| —— | 报告 + ZIP（19.8 KB）完成 |

## 2026-11-28：公开资料库

- 构建 `chatgpt_public_archive`：71 个文本文件、969 KB、18 个二进制登记未转换

## 2026-11-28 下午：Stage 3 Step 5-A 颤音实验（两次渲染）

| 时间 | 事件 | 阶段 | 状态 | 重要参数 | 主要结果 | 未解决问题 | 报告/产物 |
|---|---|---|---|---|---|---|---|
| 13:12 | 第一次尝试：v1 补丁把 `_apply_vibrato` 插在 `@staticmethod` 与 `_alloc` 之间，`_alloc` 失去装饰器 | Step5-A | **失败** | steps=20，5 音符 | 渲染首音符 `TypeError`，**无音频产出** | 补丁位置错误 | `stage3_step5a_vibrato_experiment_report.md` |
| 13:19 | 修正为 v2 补丁（AST 断言校验装饰器归属） | Step5-A | 通过 | `vib_off` 等价性门禁 | 静态验证 **17 项 + A1/A2 共 2 项全部 PASS**（`all_checks_passed=true`）；另有 11 项 AST 断言（S0–S2、A1–A8）全 PASS | — | `stage3_step5a_static_validation.json`、`stage3_step5a_r_ast_assert.json` |
| 13:19 | 第二次尝试：steps=20 跑 4/5 音符后超时 | Step5-A | **失败** | steps=20；上限 290 s | 耗时 356.89 s > 290 s，仅完成 4/5 音符，**无音频产出**；`src/engines.py` 已还原 | 渲染时长 vs CPU 抢占 | `stage3_step5a_render_log.json` |
| 14:01 | 关掉浏览器后预检内存与负载 | Step5-A 前置 | 未达标但继续 | — | 内存 1479–1514 MB、CPU 99.9%——**2 GB 门槛未通过**，仍按主会话授权继续 | 可用 RAM 不足 2 GB | — |
| 14:12 | **Step5-A-R 短渲染完成** | Step5-A-R | **成功** | 2 音符、steps=20、颤音 5.5 Hz / ±15 cents、ramp 0.12 s | **1.5093 s WAV、48.96 s 渲染、峰值 −1.00 dBFS、DC 0、无削波**；源码已还原 | 无法确定颤音是否进入输出 | `stage3_step5a_r_vibrato_short_render_report.md`、`stage3_step5a_r_render_log.json` |
| 14:55 | Step5-A-R 报告完成（含 A/B 归一化副本与门槛偏离声明） | Step5-A-R | 完成 | RMS 目标 −19.17 dBFS（纯线性增益） | 生成 A（基线）/B（颤音）试听文件与原始渲染文件 | A/B 来源不同批次 | `stage3_step5a_r_README.md` |
| 15:20 | **用户试听 A/B** | Step5-A-R | 用户反馈 | — | 用户原话：**「没啥改变」**（AI 未试听） | 听感主观、样本极短 | — |

## 2026-11-28 下午：Stage 3 Step 5-A-R2 离线核验（零渲染）

| 时间 | 事件 | 阶段 | 状态 | 重要参数 | 主要结果 | 未解决问题 | 报告/产物 |
|---|---|---|---|---|---|---|---|
| 15:28 | WAV 元数据与 SHA256 独立重算 | Step5-A-R2 | 完成 | 66560 样本 / 44100 Hz / 16 bit 单声道 / 1.509297 s | 原始渲染 RMS −6.3399、峰值 −1.0002 dBFS；A/B 均 −19.1734 dBFS | — | `stage3_step5a_r2_wav_metadata.json` |
| 15:35 | R2 离线核验报告完成（零渲染） | Step5-A-R2 | **完成** | 自相关 NCCF 追踪 40 ms 窗 / 5 ms 移；5.5 Hz 正弦拟合 | 见下三行 | 见下三行 | `stage3_step5a_r2_offline_verification_report.md` |
| 15:40 | 离线复算确认输入 F0 | Step5-A-R2 | [A] 已确认 | 源码 ast 抽取复算；fps 86.1328125 | **输入 F0 稳态度幅 14.995 / 14.997 cents**，与解析公式逐帧 0 偏差；5.5 Hz 成立；**不是运行时数组**（`feed["f0"]` 未落盘） | 实际送入模型的数组未被直接观测 | `stage3_step5a_r2_input_f0_recompute.json` |
| 15:40 | 输出 WAV 音高追踪 | Step5-A-R2 | [A] 已确认 | 5.5 Hz 拟合；每音符剔除两端各 10 帧 | **输出检出 5.50 Hz 周期起伏，幅度 10.17 / 12.75 cents**（输入约 15），A 基线同频点仅 3.94 / 1.24 cents；**输出幅度低于输入端，衰减位置未确定** | 衰减发生在 mel 层还是声码器层未分离；仅约 3 个可观察周期 | `stage3_step5a_r2_output_f0_tracking.json` |
| 15:40 | A/B 身份与对齐重算 | Step5-A-R2 | [A] 已确认 | 原始文件直接复算 | 均 66560 样本、RMS 差 **0.00001 dB**、包络最佳延迟 **0 ms**、波形相关约 **0.135**；B = 原始渲染 ×0.228204；A = Step2 前 66560 样本 ×0.227895 | **A 与 B 不同批次**，不能证明只差颤音 | `stage3_step5a_r2_ab_identity_alignment.json` |
| 15:40 | 资料库只读核查（仅 GET） | Step5-A-R2 | 完成 | 6 个页面 | 均 HTTP 200；线上 A/B WAV 与本地逐字节一致 | 当时线上 timeline/AI_CONTEXT/manifest 已过期 | `stage3_step5a_r2_library_readonly_check.json` |
| 17:00 | **资料库同步与一致性修复（本文件即其产物之一）** | Step5-A-R2 收尾 | 完成 | 纯文档，零渲染/零推理/零推送 | 修 `AI_CONTEXT.md` 文件头与 D 类问题、`index.html` 首页「最新进度」、`README.md` R2 入口、`timeline.md` 本两段补字段、`manifest.json` 重建、A/B JSON 路径纠正 | **远端网页是否已同步由主会话上传后核验**；下一步渲染仍未获批 | `stage3_step5a_r2_library_sync_report.md` |

> **R2 未解决问题（汇总）**：颤音衰减机制未知；可观察周期仅约 3 个，不支持高精度频率测量；`feed["f0"]` 未落盘；A/B 非同批次；感知响度未验证；沙箱拒绝读取可用内存/CPU 读数。
