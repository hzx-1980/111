# AI_CONTEXT.md — SVS-Agent 项目上下文汇总

> 这是供 AI 首先阅读的核心文件。**所有结论都标注了证据等级**，请勿把「推测」当「事实」。
> 生成时间：2026-11-28　｜　对应阶段：Stage 3 Step 4 完成

---

## 1. 项目是什么

**SVS-Agent** 是一个个人学习性质、**非商业**的中文 AI 歌声合成（SVS, Singing Voice Synthesis）实验项目。

目标：让 AI Agent 能按「指定旋律 + 指定歌词」生成可听的歌声 WAV，而不是随意生成一段音乐。

- 项目目录（原机）：`C:\Users\730\.dsh\dsh_orb\svs-research`
- 声线库（原机，只读）：`E:\svs`
- 当前引擎：**Qixuan（绮萱）v2.7.0 DiffSinger ONNX 声库 + openvpi pc_nsf_hifigan 声码器**
- Agent：DeepSeek Harness + DeepSeek-V4.1-Flash

---

## 2. 硬件环境（真实、已实测）

| 项 | 值 |
|---|---|
| CPU | AMD Athlon X4 730，2核4线程，2.8GHz，**无 AVX2**（2014 年 FM2+ 平台） |
| 主板 | SOYO SY-A68M FS S1（A68H，FM2+，DDR3） |
| RAM | 8 GB DDR3-1333（**实际可用通常 1.2–2.4 GB**） |
| GPU | NVIDIA GTS 450，512 MB → **视为不可用，禁止任何 CUDA 方案** |
| 磁盘 | C: 118.8GB SSD（剩约 22GB）；D: 222GB HDD；E: 223.8GB HDD |
| Python | 3.13.12 @ `E:\Python313`（已装 numpy / onnxruntime / onnx / pypinyin / Pillow） |
| ffmpeg | `D:\self\ffmpeg-master-latest-win64-gpl\bin\ffmpeg.exe`（可用） |

**预算约束**：总上限 30 元人民币，当前累计花费 **0 元**（全部开源免费）。

---

## 3. 已完成的工作（按阶段）

| 阶段 | 内容 | 结论 | 报告文件 |
|---|---|---|---|
| Stage 1 | 环境审查 + 技术调研（Cantor / OpenUtau / UTAU / DiffSinger 对比） | Cantor 是 Rust 写的完整 SVS 工作站（CLI+HTTP+MCP，纯 CPU），但**无预编译二进制、Windows 未测试、需自建**；OpenUtau 易用但**无 CLI**、且能完美复用现有声库 | `报告.md` |
| Stage 2 | 补建数据层（song.json/校验器/MIDI/USTX/引擎适配层），跑通首次短片段渲染 | **成功**：3.75 s，steps=40，耗时 94.55 s，**5/5 音符音高误差 ≤3.1 cents**，无削波 | `阶段2报告.md` |
| Stage 3-1 | 音频诊断（客观测量 + 代码审计） | 定位到 4 个交界谱相关下降、`xf_f` 交叉淡化**算了没用**、DC 与近削波问题 | `audio_diagnosis.md` |
| Stage 3-2 | 受控修复（电平 + 交界淡化） | **电平修复成功**（Peak −0.01→−1.00 dBFS、近削波 7905→0、DC→0）；**交界淡化失败**（只覆盖 2/4 交界、各 1 帧，听感无改善） | `stage3__step2__step2_report.md` |
| Stage 3-3 | 静态诊断（数据流 / 模型接口 / 逐音符结构 / dsdur 等） | 发现**条件输入造假**：`breathiness` 全 0、`voicing` 三档阶梯、`f0` 常数方波，而模型声明 `use_*_embed=true` | `stage3__step3__stage3_step3_diagnostic_report.md` |
| Stage 3-4 | 零渲染验证（E0/E2/E3/E1） | E0/E2/E3 完成；**E1 因可用内存 1.47GB < 1.5GB 门槛，按规则跳过** | `stage3__step4__stage3_step4_zero_render_validation_report.md` |
| Stage 3-5A | 单变量颤音实验（5.5Hz / ±15cents） | **代码正确、静态验证 17+2 项全过，但渲染超时（356.89s > 290s，完成 4/5 音符），无音频产出**；`src/engines.py` 已还原 | `stage3_step5a_vibrato_experiment_report.md` |
| Stage 3-5A-R | 2 音符极短颤音复验 | **渲染成功**：1.5093 s、steps=20、48.96 s、峰值 −1.00 dBFS、DC 0、无削波；关闭浏览器后内存 2276 MB、负载降到 76% （⚠️ **RAM 1479–1514 MB < 2 GB 门槛，经主会话授权执行**；用户试听：**「没啥改变」**） | `stage3_step5a_r_vibrato_short_render_report.md` |
| Stage 3-5A-R2 | 颤音输出离线核验（零渲染） | **输入 F0 确有 14.995 cents 颤音**（与公式 0 偏差）；**输出 WAV 检出 5.50 Hz 周期但幅度衰减到 10.2/12.7 cents（保留 68%/85%）**；A/B 身份与等响度已用原始文件重算确认 | `stage3_step5a_r2_offline_verification_report.md` |

---

## 4. 关键结论（严格分级）

### A 类 · 已确认事实（有直接源码/数据证据）

1. **`sum(durations) ≡ 音符 slot 长度**（`diag_step4_source_snapshot__engines.py` L201–239 由构造保证），模型输出长度被钉死，**不存在 rest 尾**。
2. **`_f0_from_notes()` 是死代码**（L143 定义，零调用点），其 docstring 所称「过渡平滑」从未生效。
3. **实际 f0 = 每个音符一个常数**（L310 `np.full`）；`vib`/`port`/`fall` 三个字段**全文件从未被读取** → **无颤音、无滑音、无 portamento**。
4. **`voicing` 只有 3 个离散值**：清辅音 0.0 / 鼻音 0.55 / 其余 1.0，**阶梯无平滑**（L221–229、L319–325）。
5. **`breathiness` 全曲 0.0**（`src__song.json` 的 `breath` 全为 0）。
6. **辅音时长硬编码 5 帧 = 58.04 ms**，全曲统一（L205）。
7. **音素 ID 表与声线库同源**（项目直接读声线库的 `phonemes.json`），149 条目 / 120 唯一 ID / **29 个跨语言共用 ID（设计如此，非错误）**。特殊音素齐全：AP=1、EP=2、GS=3、SP=4。
8. **f0 曲线上无任何零值段**（音符首尾相接，无间隙）。
9. **电平修复数据**：修复前 Peak −0.01 dBFS / RMS −5.40 dBFS / DC −0.014174 / 近削波 7905 样本 → 修复后 Peak −1.00 dBFS / RMS −6.72 dBFS / DC ≈0 / 近削波 0。
11. **颤音已在输出中检出但被削弱**：输入 15.0 cents → 输出 10.2/12.7 cents（保留 68%/85%），衰减主要机制未验证。
10. **声学模型原始输出峰值 ≈1.013（>1.0）**，这是旧代码做「整体归一」的直接原因。

### B 类 · 高可信推测（多项证据，但未实际验证）

1. **条件输入与训练分布不匹配是「刺耳/不自然」的主要嫌疑**：模型 `stage3__step4__source_snapshot__voicebank_dsconfig.yaml` 声明 `use_breathiness_embed=true`、`use_voicing_embed=true`、`use_key_shift_embed=true`、`use_speed_embed=true`，而代码喂的是常数与阶梯。
2. **逐音符独立前向**导致模型不知道下一个音，元音收尾按「结束方式」衰减，交界处谱相关下降（0.55–0.78 vs 全局中位 0.937）。
3. **1 帧（11.61 ms）的 Mel 交叉淡化对 30–60 ms 尺度的断裂量级不够**。
4. **颤音对渲染耗时的影响可忽略**（65 帧 numpy 运算），本次渲染慢 4 倍源于外部 CPU 抢占（负载 85–90%）。

### C 类 · 低可信推测

1. `diag_step4_source_snapshot__phonemize.py` 的极简 YAML 解析器（只认 `- grapheme:` / `  phonemes:` / `  - Y`）在复杂 YAML 上会失败（本曲未触发）。

### D 类 · 未验证问题

1. **`durations` 在 acoustic 模型内部的确切语义**（帧 / 其它）—— 需读 ONNX 图或上游文档，本次 E1 因内存门槛未做。
2. 模型对常数 f0、三档 voicing 的容错程度。
3. `breathiness` 是否有实际作用（全 0 是否等价于"无气息"）。
4. 声码器是否是非谐波噪声（历史测得 12.9% 能量不在谐波上）的主要来源。

### 用户实际听感（**最重要的一手证据，非测量可得**）

对 Stage 3-2 修复后音频逐项反馈：

- 音符交界是否断裂 → **已不是问题**
- 是否仍有轰鸣 → **仍有**
- 是否仍有刺耳高频 → **仍有**
- 是否有突然音量跳变 → **仍有**
- 元音/辅音是否自然 → **不自然**
- 明显音高错误 → 可接受
- 末尾截断 → 无

> 这组反馈排除了「电平/DC/交界硬切」是主因，把矛头指向**条件输入**与**逐音符结构**。

---

## 5. 重要技术参数（复现必读）

```
采样率 sr          = 44100
hop                = 512
fps                = 44100/512 = 86.1328 帧/秒
1 帧               = 11.61 ms
mel 维度           = 128
mel_fmin/fmax      = 40 / 16000
mel_base / scale   = e / slaney
win / fft          = 2048 / 2048
声学模型 depth     = 0.6（max_depth）
声学模型 steps     = 40（Stage2）/ 20（Stage3-2 受控渲染）
声学模型输入       = tokens, languages, durations(int64) + f0, breathiness, voicing, gender, velocity(float) + depth, steps(标量)
声学模型输出       = mel [1, F, 128]
声码器输入         = mel, f0
声码器输出         = wav
语言 ID            = en=1, ja=2, zh=3
测试用例           = 5 音符，MIDI 67/64/62/60/62（392/330/294/262/294 Hz），BPM 80，C 大调，3.75 s
```

**渲染耗时实测**：steps=40、5 音符、3.75 s 音频 → **94.55 s**（另一次高负载下 290 s）。声码器约占六成（0.071 s/帧）。

---

## 6. 下一步计划（仅建议，均需批准）

| 优先级 | 实验 | 目的 | 资源 |
|---|---|---|---|
| P0 | 补做 E1（读 acoustic ONNX 图，查 `CumSum`/`Expand` 节点与 `durations` 语义） | 验证 durations 疑点 | 零渲染；需可用内存 ≥1.5GB |
| P1 | **只给 f0 加 5.5 Hz / ±15 cents 颤音**，其余不动 | 验证颤音是否改善「不自然」 | 1 次渲染，约 2–5 分钟 |
| P2 | **只把 voicing 由阶梯改为平滑斜坡** | 验证阶梯是否致刺耳 | 1 次渲染 |
| P3 | **只把 breathiness 从 0.0 改为 0.1** | 验证 breathiness 是否有作用 | 1 次渲染 |
| P4 | 接 `dsdur` / `dsvariance` / `dspitch` 三个模型 | 从根本上修复条件输入 | 需新增推理链路，工作量大 |

**明确不建议**：盲目 EQ / 压缩 / 高通、延长交叉淡化（已冻结）、一次改多个参数、长音频或多轮批量渲染。

**冻结项**：Stage3-2 的交叉淡化代码不再修改（证据显示方向错误）。

---


### 可试听音频（新增）

- `stage3_step5a_r_A_baseline_2notes.wav` —— 基线，**无颤音**（取 Step2 steps=20 渲染的前 1.5093 s）
- `stage3_step5a_r_B_vibrato_2notes.wav` —— 实验，**有 5.5Hz/±15cents 颤音**
- 两者均由纯线性增益归一到 RMS −19.17 dBFS（无 EQ/压缩/限幅/高通）
- ⚠️ **重要限制**：**A 来自前一个渲染批次**（Stage3 Step2，不同时间），**B 来自 Step5-A-R 本轮渲染**。二者虽同 steps=20、同 song、同源码，但**不是同一次运行的输出**，存在批次间差异。**不能声称"除颤音外完全一致"。**
- 已核验（R2）：B = 原始渲染 ×0.228204（残差 1.1e−4）；A = Step2 前 66560 样本 ×0.227895（相关 0.99999999）；等响度差 0.00001 dB；两者均 66560 样本
- 原始渲染（未归一化，−6.34 dBFS）：`stage3_step5a_r_ORIGINAL_render_-6.34dBFS.wav`

## 7. 重要文件索引

| 用途 | 路径 |
|---|---|
| 本文件（AI 首先读） | `AI_CONTEXT.md` |
| 网页导航 | `index.html` |
| 项目总览 | `project_overview.md` |
| 发展时间线 | `timeline.md` |
| 文件清单（机器可读） | `manifest.json` |
| 第一阶段调研 | `报告.md` |
| 第二阶段报告 | `阶段2报告.md` |
| 第三阶段第一步诊断 | `audio_diagnosis.md` |
| 第三阶段第二步修复 | `stage3__step2__step2_report.md` |
| 第三阶段第三部诊断 | `stage3__step3__stage3_step3_diagnostic_report.md` |
| 第三阶段第四步验证 | `stage3__step4__stage3_step4_zero_render_validation_report.md` |
| 第三阶段第五步A（颤音） | `stage3_step5a_vibrato_experiment_report.md` |
| 核心引擎源码 | `src__engines.py` |
| 音素转换 | `src__phonemize.py` |
| 音乐数据源 | `src__song.json` |
| 声学模型配置 | `stage3__step4__source_snapshot__voicebank_dsconfig.yaml`（若存在） |

---

## 8. 信息来源与可信度说明

- **测量数据**（Peak/RMS/DC/频谱/音高）来自真实运行的 Python 脚本，脚本与原始 JSON 均在 `diagnostics/` 下。
- **听感结论**全部来自**用户本人试听**，标注为「用户陈述」。
- **AI 从未听过音频**，报告中的任何「听起来如何」都是推测。
- 历史报告曾出现 **1–4 kHz 占比数值不一致**（不同文件/不同归一化基准），引用时须注明来源，不可当作定论。
- 二进制文件（WAV/zip/npy/USTX/MIDI）**未转换**，仅在 `manifest.json` 的 `skipped_binary` 中登记路径与大小，其存在性可用原机验证。