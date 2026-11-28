# SVS-Agent — Stage 3 Step 3 审查包（Review Package）

> 本压缩包是 **Stage 3 第三步（静态审查 / 诊断 / 打包）** 的交付物。
> **生成时间**：2026-11-28（Asia/Shanghai）｜ **生成者**：AI（AI 未试听任何音频）
> **一句话**：本阶段**没有修改源码、没有渲染、没有推理、没有安装/下载、没有改动声线库**；只读文件 + 汇总已有诊断数据 + 提出（未执行）后续实验方案。

---

## 1. 项目简介

SVS-Agent 是一个"AI 自动作词 → 作曲 → 合成中文歌声"的项目，工作目录
`C:\Users\730\.dsh\dsh_orb\svs-research`。

- **数据层**：`song.json`（唯一真相源：meta / sections / tracks / notes）
- **引擎层**：`src\engines.py` 统一适配层
  - `DiffSingerEngine`（主路线）：本地 ONNX，Qixuan v2.7.0 声线 + `pc_nsf_hifigan` 声码器，纯 CPU
  - `CantorEngine`（备选）：本机未安装，仅桩
  - `MockEngine`（正弦波）：只验证管线
- **声线库（只读）**：`E:\svs\qixuan\Qixuan_v2.7.0_DiffSinger_OpenUtau\`
- **声码器（只读）**：`E:\svs\vocoder_2025.02.onnx`

---

## 2. 当前阶段

**Stage 3 · 第三步**（前两步已完成）：

| 步骤 | 内容 | 结果 |
|---|---|---|
| Step 1 | 审计与诊断（不修代码） | `audio_diagnosis.md`；指出 xf 参数算了不用、电平顶到满刻度等 |
| Step 2 | 受控修复（电平 / 交界淡化 / 取整） + **唯一 1 次**渲染 | `stage3\step2\step2_report.md`；Peak −1.00 dBFS、DC≈0、近削波 0 |
| **Step 3（本包）** | **纯静态审查 + 诊断报告 + 打包** | 本包 |

**用户已确认的听感事实**（Step2 之后，最高权证据）：
修复后音频**仍存在轰鸣、刺耳、音色不自然、音量跳变**；交界断裂**已不是主要问题**；音高可接受；末尾无截断。

---

## 3. 本阶段目标

1. 对**当前源码**（`src\engines.py`，29772 B / 554 行）做完整数据流静态审查；
2. 检查 Acoustic Model / Vocoder / 两者兼容性 / Mel 时间轴；
3. 对 `dsdur`、`dsvariance`、`dspitch` 做**静态**检查（不推理）；
4. 复核历史数据一致性（特别是 **1–4 kHz 占比口径冲突**），**不为此重跑高负载分析**；
5. 给出"轰鸣 / 刺耳 / 音色不自然 / 音符间断"的候选根因排序（明确标注证据强度）；
6. 提出**低资源、单变量**的后续实验方案（**只提出，不执行**）；
7. 打包成可审查的归档。

---

## 4. 本阶段检查范围

| 编号 | 检查项 | 落点 |
|---|---|---|
| A | 数据流图（song.json → 音素 → mel → wav） | 报告 §5 |
| B | Acoustic Model 调用契约 + `dsconfig.yaml` | 报告 §6 |
| C | Vocoder 调用契约 + `vocoder_io.json` + `vocoder.yaml` | 报告 §7 |
| D | 两者兼容性（12 项逐项比对） | 报告 §8 |
| E | Mel 数据与时间轴（取整链 / 帧数 / 空洞 / 尾部） | 报告 §9 |
| F | 逐音符独立生成结构性分析 | 报告 §10 |
| G | `dsdur` / `dsvariance` / `dspitch` 静态检查 | 报告 §11 |
| H | 四类听感候选根因排序 | 报告 §12–§15 |
| I | 历史数据一致性（1–4 kHz 口径） | 报告 §16 |
| J | 资源与安全检查 | 报告 §18 |

---

## 5. 本阶段**未**执行的事项（逐条声明）

| 动作 | 执行情况 |
|---|---|
| 修改任何源码（含 `src\engines.py`） | ❌ 未执行 |
| 渲染 / 生成任何 WAV | ❌ 未执行 |
| 运行模型推理（onnxruntime `.run`） | ❌ 未执行 |
| **打开任何 `.onnx` 文件** | ❌ 未执行（因此模型 IO 只能引用第一步 `vocoder_io.json`） |
| 安装 / 升级 / 卸载 Python 包 | ❌ 未执行（`onnx 1.23.2` 已预装，其依赖也在） |
| 下载文件 / 联网 | ❌ 未执行 |
| 修改声线库 `E:\svs\qixuan\...` 或声码器 | ❌ 未执行（只读 yaml/json 文本） |
| 关闭 / 终止任何应用或进程 | ❌ 未执行 |
| 试听音频 | ❌ 未执行（AI 无法听音） |
| 高负载分析（FFT / 自相关 / 批量 numpy） | ❌ 未执行 |
| 进入 Stage3 Step4 | ❌ 未执行（等待用户指示） |

> **过程记录**：本阶段早期为读取 14 MB 的 `dsdict-zh.yaml` 做了两次正则扫描，命令超时后被**后台化**并**自然结束**（只读、无输出）。**没有杀进程、没有修改文件**。之后改为只读前 N 行的轻量方式。

---

## 6. 报告文件位置

| 文件 | 说明 |
|---|---|
| `reports/stage3_step3_diagnostic_report.md` | **核心诊断报告**（约 72 KB，含 §0–§21 + 附录 A/B） |
| `README.md`（本文件） | 包说明与审查指引 |

## 7. 诊断数据文件位置

| 文件 | 来源 | 说明 |
|---|---|---|
| `diagnostics/manifest_current.json` | **本阶段生成** | 项目文件静态清单：86 个文件 + SHA256 + 字节数 + 时间戳（不含备份副本）。**仅目录+哈希，未解析内容** |
| `diagnostics/structure_checks.json` | **本阶段生成** | 结构检查结果（兼容性矩阵、时间轴、交叉淡化、结构性断言、辅助模型、durations 疑点、历史数据口径、候选根因排序、实验方案） |
| `diagnostics/model_config/dsconfig_acoustic.yaml` | 拷贝自声线库（只读） | Acoustic 模型配置 |
| `diagnostics/model_config/dsconfig_dsdur.yaml` | 同上 | dur 模型族配置 |
| `diagnostics/model_config/dsconfig_dsvariance.yaml` | 同上 | variance 模型族配置 |
| `diagnostics/model_config/dsconfig_dspitch.yaml` | 同上 | pitch 模型族配置 |
| `diagnostics/model_config/vocoder.yaml` | 拷贝自 `E:\svs`（只读） | 声码器配置 |
| `diagnostics/model_config/acoustic.phonemes.json` | 拷贝自声线库 | Acoustic 音素表（149 项） |
| `diagnostics/model_config/acoustic.languages.json` | 拷贝自声线库 | 语言表（en1/ja2/zh3） |
| `diagnostics/previous_measurements/*` | 项目内既有文件的原样副本 | 见 `diagnostics/previous_measurements/SOURCE_NOTE.md` |

> ⚠️ **口径警告**：`previous_measurements/` 下的数字**不是本阶段测量的**，是历史文件原样拷贝。其中 **1–4 kHz 占比存在两套口径（45.753% vs 56.76%），相差约 11 个百分点**，**不得作为确定性结论引用**（详见报告 §16）。

## 8. 源码快照与版本说明

`source_snapshot/` 内是**当前版本**（`src\engines.py` = 29772 B / 554 行 / SHA256 前 32 = `072839F2DB4F6EE7002337E058A3D42F`）的只读副本：

| 文件 | 字节 | 为什么纳入 |
|---|---|---|
| `src/engines.py` | 29772 | **核心**：渲染主流程、电平、交界淡化、时间轴 |
| `src/phonemize.py` | 4608 | 歌词 → 拼音 → 音素 → ID（dsdict 极简解析器） |
| `src/song.json` | 1527 | 输入数据（唯一真相源） |
| `src/run_stage2_test.py` | 5826 | 驱动 + 内存保护阈值（判断"资源约束"的实物） |

**明确未纳入**（避免无关内容 / 体积）：
- 模型权重（`.onnx`，最大 279 MB）、声线库图片、`Terms_of_Use.pdf`
- `src\render_smoke.py`、`song2midi.py`、`song2ustx.py`、`validate_song.py`、`verify_song_json.py`、`check_routes.py`、`selfcheck_ae.py`、`audio_metrics.py`（**不参与声音生成**，与本次诊断无直接关系）
- `__pycache__`、`.npy` mel dump、任何 WAV、任何 zip
- `stage3\review_package\` 与 `stage3\stage3_step2_backup*\`（旧版本副本，容易误用）

> ### ⚠️ 源码快照仅为审查副本
> 1. **不是可运行交付物**：它缺少 `src\` 下的其余模块，直接运行会 `ImportError`。
> 2. **不是"当前源码"本身**：真源在 `C:\Users\730\.dsh\dsh_orb\svs-research\src\`。**本阶段对原文件未做任何修改、未覆盖、未移动、未删除。**
> 3. **不要用本快照改代码**：任何修复都应在原项目目录进行（并经用户批准）。
> 4. **不要再把 `stage3\review_package\src\engines.py`（22116 B）当参考**——那是 Stage3 第一步的更旧版本。

## 9. 历史资料

`historical_reference/` 仅纳入**与本阶段诊断直接相关**的 6 份：

| 文件 | 为什么要 |
|---|---|
| `audio_diagnosis.md` | Stage3 第一步的完整诊断（断裂/轰鸣/刺耳的原始证据、C1–C12 代码审计） |
| `stage2_report.md` | Stage3 第二步完整报告（电平修复、淡化结果、F0 验证） |
| `简洁总结.md` | 第二步摘要（**含用户 7 项试听反馈表**，本节最重要的一条证据） |
| `阶段2报告.md` | 阶段 2 报告（含 **86 Hz 嗡鸣的实测记录**，是 R2 候选根因的出处） |
| `render_log.txt` | 第二步唯一一次渲染的逐行日志（时间/内存/帧边界） |
| `xf_applied_check.json` | 淡化是否真的进入拼接的离线核对结果 |

**未纳入**：`报告.md`（阶段 1，1311 行，与本次音质诊断关系较远）、`stage3\review_package\`、`stage3\SVS-Agent_Stage3_Review.zip`、所有 WAV。

---

## 10. 当前已知问题（用户确认 / 客观可查）

| # | 问题 | 状态 |
|---|---|---|
| 1 | **轰鸣**（用户听感） | **仍存在**（用户 2026-11-28 确认） |
| 2 | **刺耳**（用户听感） | **仍存在** |
| 3 | **音色不自然 / 元音辅音不自然** | **仍存在** |
| 4 | **音量突然跳变** | **仍存在** |
| 5 | 电平 Peak/RMS/DC/近削波 | ✅ 已修复（−1.00 dBFS / −6.72 dBFS / ≈0 / 0） |
| 6 | 音符交界断裂 | ✅ 用户确认已不是主要问题 |
| 7 | 交界淡化实际效果 | ⚠️ 仅 2/4 交界、各 1 帧（11.61 ms）；**已冻结，不再加长** |
| 8 | 末尾截断 | ✅ 不存在（round=ceil=323） |

---

## 11. 尚未验证的关键问题

| # | 问题 | 卡在哪 |
|---|---|---|
| U1 | `durations` 的语义是"帧"还是别的东西？（本报告 §6.2 的核心疑点） | 需要读 acoustic / dsdur 的 ONNX 图（本阶段**未打开 .onnx**） |
| U2 | 当前声码器实际收到的 `f0` 里**是否有等长的 `f0==0` 段**？ | `f0_all` 未落盘；渲染报告只记了长度 |
| U3 | mel 的数值刻度是否落在声码器训练分布内？ | 声码器 yaml 未给输入刻度要求 |
| U4 | "轰鸣"对应"基频过强"还是"交界低频冲击"？ | 只能靠对照试听 |
| U5 | "刺耳"是否主要由 `breathiness/voicing` 常数化造成？ | 需要单变量渲染（E4） |
| U6 | 1–4 kHz 的真实占比 | 两套口径相差 11 个百分点，不重跑无法统一 |

---

## 12. 下一阶段建议（**仅建议，未执行，需逐项批准**）

**第一批：零渲染（秒级、零安装、无推理）——建议优先批准**

| 编号 | 实验 | 回答 |
|---|---|---|
| E0 | `plan()` 静态核对（**不加载模型**），把 tokens / durations / voicing 曲线落盘 | C5–C7 的可复现证据 |
| E1 | **只读** ONNX 的输入输出名与维度（不建 session、不 run） | **U1**（durations 语义）、辅助模型接口 |
| E2 | 4 份 `*.phonemes.json` 的 ID 表 diff | 接入辅助模型时的 ID 错位风险 |
| E3 | 离线重算 `f0_all`（不推理），统计连续 `f0==0` 段长度 | **U2** |

**第二批：单变量单次渲染（每项独立批准，最多 1 次渲染）**

| 编号 | 单变量 |
|---|---|
| E4 | 只改 `breathiness`/`voicing` 曲线 |
| E5 | 只给 `f0` 加起音滑音 + 颤音 |
| E6 | 只把辅音时长按音素分档 |
| E7 | 只把 steps 20 → 40（最贵，放最后） |

**明确不建议**：延长交界淡化、盲目 EQ/压缩/限幅/高通、一次接多个辅助模型、整句一次前向、训练/微调、批量或长音频渲染。

**资源前提**：RAM 8 GB（实测最低可用 875 MB）、CPU 4 线程且**无 AVX2**、GPU 512 MB 不可用、预算 0–30 元（本方案是本地免费）。

> **本包不包含任何实验脚本——E0–E7 均未执行，也未编写。**

---

## 13. 如何使用该压缩包进行后续审查

1. **先读** `reports/stage3_step3_diagnostic_report.md` 的
   §0（证据分级）→ §17（已确认/未验证/证据不足）→ §21（当前阶段结论）→ §19（实验方案）。
   这三节足够判断"该不该批准下一步"。
2. **要核对某个数字**：到 `diagnostics/previous_measurements/` 找原文件，或读 `diagnostics/structure_checks.json` 里对应条目的 `source` 字段——每个数值都标注了它来自哪个文件 / 哪个字段 / 是否为本阶段推导。
3. **要核对某段代码**：用 `source_snapshot/src/engines.py`，**按报告附录 A 的行号索引**（行号对应当前 554 行版本）。
4. **要判断兼容性**：`diagnostics/model_config/` 下 7 份配置可直接对照报告 §8 的 12 项矩阵。
5. **⚠️ 引用历史数字时的三条纪律**：
   - 1–4 kHz 占比**有两套口径**，必须同时写出"来源文件 + 测量对象 + 口径"；
   - `deep_dive.py` 的 `residualByBandPct`（逐帧、残差内部）与 `bandMedian`（全曲中位）**不是同一个量**；
   - `p01_offline_result.json` 的 `spectrumMaxDeviationDb = 118.11 dB` 是**已知工具缺陷**，**不要引用**。
6. **不要**用本包中的源码副本替换原项目源码；**不要**用本包判断"音频听感"（AI 未试听）。

---

## 14. 包的完整性

| 项 | 状态 |
|---|---|
| 未包含模型权重（`.onnx`） | ✅ |
| 未包含任何 WAV / `.npy` | ✅ |
| 未包含密钥 / 令牌 / 账号 / 邮箱 / 个人信息 | ✅（构建时已扫描 `api_key|secret|password|token|Bearer|sk-...`，仅命中代码里合法的 `tokens` 变量名） |
| 未包含未经授权下载的文件 | ✅（本阶段零下载） |
| 未包含 `stage3\review_package\` 旧版本副本 | ✅ |
| 源码副本与当前版本哈希一致 | ✅ `072839F2DB4F6EE7002337E058A3D42F` |

---

*本包为 Stage 3 Step 3 的归档。**Stage 3 Step 4 未开始**，等待用户下一步指示。*
