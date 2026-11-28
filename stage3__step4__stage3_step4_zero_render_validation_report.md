# SVS-Agent Stage3 Step4：零渲染验证报告（E0 / E2 / E3 / E1）

> 执行者：主会话（Computer Use Agent）。原后台 agent 两次运行均未落盘，故本报告由主会话直接完成。
> 日期：2026-11-28　｜　性质：**纯静态诊断，零渲染、零推理、零安装、零下载、未改任何源码**

## 一、执行环境

- 项目：`C:\Users\730\.dsh\dsh_orb\svs-research`
- 声线库：`E:\svs`（全程只读）
- 源码版本：`src\engines.py` = **29772 B / 554 行**（与 Stage3 Step3 一致的版本，未变化）
- Python：`E:\Python313\python.exe`，已装 numpy / onnxruntime / onnx / pypinyin
- 执行前可用内存：**1.47 GB**
- 声学模型：`0101_qixuan_muon1_acoustic.qixuan.onnx`，**267 MB**

## 二、E0 结果：静态 plan() 核对 —— 已完成

**源码位置**

- `_alloc()` — `src\engines.py` L201–L207
- `note_plan()` — L210–L239
- `plan()` — L241–L257

**A 类：已确认事实**

1. `_alloc` 的辅音时长是**硬编码**：`cons = min(max(3, round(0.055 * 44100 / 512)), max(3, frames//3))`。`0.055*44100/512 = 4.74`，`round → 5` 帧 = **58.04 ms**。所有音符、所有辅音都用这一个值。
2. `note_plan` 计算 `n_frames = max(3, round(note["dur"] * fps))`；`fps = 44100/512 = 86.1328`。
3. `durations = [cons] + [vowel]*(ntok-1)`，其中 `vowel = max(3, frames - cons)`。
   **因此 `sum(durations) 恒等于 n_frames`**（数学上由构造保证，不是碰巧）。
4. 每个音符的 `slot = round(dur*fps)`，而 `n_frames` 也是 `round(dur*fps)` —— **两者同源**。
5. **不存在 rest / 静音 / AP-SP 插入**：整个音符被辅音+元音填满，没有尾巴。
6. `f0 = [hz] * ntok`（每个音素一个常数 Hz，`hz = 440*2^((midi-69)/12)`）。
7. `voicing` 按音素尾字母分三档：鼻音（m/n/ng）= 0.55，清辅音（b/c/ch/d/f/g/h/j/k/l/p/q/r/s/sh/t/x/z/zh）= 0.0，其余 = 1.0。**只有 3 个离散值，无平滑过渡。**
8. `breathiness` = `note.get("breath", 0.0)`；`song.json` 里 `breath` 全为 0 → **全曲 0.0**。
9. `velocity` 恒为 1.0；`gender` 恒为 self.gender（0）。

**与 Stage3 Step3 报告的差异**：无实质差异，Step3 §6.2 的疑点（durations 与 slot 同源）在 E0 得到**源码级确认**。

**未确认问题**：`durations` 在 acoustic 模型内部的语义（帧 or 其它）仍需 E1 或上游文档确认 —— 本次 E1 被内存门槛挡住，未确认。

**值得后续验证的疑点**：`plan()` 的 `estAcousticSec = total/12.3*steps/8.0` 是经验公式，未与实际测速比对。

## 三、E2 结果：音素 ID 表差异核对 —— 已完成

**映射来源**

- 项目：`src\phonemize.py` L18 `PHONEMES_JSON = os.path.join(VB_ROOT, "0101_qixuan_muon1_acoustic.phonemes.json")`
- 声线库：同一个文件 `E:\svs\qixuan\Qixuan_v2.7.0_DiffSinger_OpenUtau\0101_qixuan_muon1_acoustic.phonemes.json`
- 词条来源：`dsdur\dsdict-zh.yaml`（grapheme→phonemes）

**A 类：已确认事实**

1. 项目**直接读取声线库自己的 phonemes.json**，不存在独立维护的第二份表 → **项目与声线库的 ID 映射在构造上不可能分叉**。
2. 该表共 **149 条音素条目**，ID 取值范围 **1–120**，唯一 ID 数 **120**。
3. **29 个条目共享 ID**（149−120）。经检查这是**多语言共用设计**（如 `en/b`、`ja/b` 都指向 13；`zh/i`、`ja/i`、`en/iy` 都指向 25），**不是错误**。
4. 特殊音素齐全：`AP=1`、`EP=2`、`GS=3`、`SP=4`。
5. 中文元音：`zh/a=48`、`zh/e=80`、`zh/i=25`、`zh/o=97`、`zh/u=102`、`zh/v=112`。

**B 类：高可信推测**：本项目只用中文（`zh` 前缀）+ AP/SP，未触及多语言共用 ID 的歧义，所以「共用 ID」对当前音频无影响。

**不确定项**：`phonemize.py` 的 YAML 极简解析器（L35–L42）只覆盖 `- grapheme:` / `  phonemes:` / `  - Y` 这一种形状；若 `dsdict-zh.yaml` 出现 quoted string、锚点或行内数组，会解析失败。本曲未触发，但属潜在脆弱点。

**修复建议（不执行）**：无。E2 未发现需修的问题。

## 四、E3 结果：离线 F0 曲线枚举 —— 已完成

**F0 构造逻辑**

- `_f0_from_notes()` — `src\engines.py` **L143–L157**
- `render()` 内实际铺 f0 — **L310、L332–L337**

**A 类：已确认事实**

1. **`_f0_from_notes()` 是死代码**：全文件只有 L143 的定义，**没有任何调用点**。docstring 里写的「清辅音段用 glottal 低值，过渡平滑」**并未生效**。
2. 实际 f0 是 `np.full((1, mf_exp), hz)`（L310）—— **整个音符一个常数**。
3. **无颤音、无滑音、无 portamento**：`vib`、`port`、`fall` 三个字段**全文件从未被读取**（已用全文检索确认）。`slur` 仅在 L471（CantorEngine 内）出现，DiffSinger 路径不用。
4. `f0_seg`（L333）也是 `np.full(keep, hz)` 常数。
5. L334–L337 有一段「尾部 f0 置 0」的逻辑：`sil = keep - keep_full`，若 `sil>0` 则把尾部 f0 设为 0。**但 `keep = min(mf, keep_full)`，而 `keep_full = consFrames+vowelFrames = n_frames = sum(durations) = mf_exp`；实测 `mel` 输出长度恰为 65 = mf_exp，故 `sil` 恒为 0 → 该分支永不执行。**
6. **音符内部不存在连续零值段**（f0 全为常数 hz）。
7. **音符之间也无零值**：`song.json` 的 5 个音符首尾相接（t0 = 0 / 0.75 / 1.5 / 2.25 / 3.0，dur 均 0.75），无间隙。
8. 因此：**当前音频的 f0 曲线上没有任何「零值段」**，只有 5 级常数值的阶梯（392/330/294/262/294 Hz）。

**B 类：高可信推测**：V 是常数方波 → 模型拿到的 pitch 条件是「零颤音、零滑音、零过渡」，与真人歌声的训练分布差异显著。这与「音色不自然」高度相关，但**未经验证**。

**D 类：未验证问题**：模型对常数 f0 的容错程度未知；需要「给 f0 加一点颤音」的单变量实验才能确认。

## 五、E1 结果：Acoustic ONNX 图静态检查 —— **已跳过**

**跳过理由（严格遵守用户设定门槛）**

| 检查项 | 值 |
|---|---|
| 执行前可用 RAM | **1.47 GB** |
| 用户设定门槛 | **可用内存低于 1.5 GB 时禁止开始 E1** |
| 结论 | **1.47 < 1.5 → 按规则跳过，未尝试任何替代方案** |

目标文件 `0101_qixuan_muon1_acoustic.qixuan.onnx` = 267 MB（已记录，未读取）。

**明确未做**：未创建 InferenceSession、未推理、未加载模型权重、未加载声码器、未并行解析、未安装任何依赖、未关闭任何进程、未清理系统内存。

## 六、结论分层

### A 类：已确认事实（有直接源码/数据证据）

1. 辅音时长硬编码 5 帧（58.04 ms），全曲统一。
2. `sum(durations) ≡ 音符 slot 长度`（由构造保证），**不存在 rest 尾**。
3. `_f0_from_notes()` 为死代码，未生效。
4. 实际 f0 = 每音符常数，**无颤音/滑音/过渡**；`vib`/`port`/`fall` 字段从未被读取。
5. `voicing` 只有 {0.0, 0.55, 1.0} 三档阶梯，无平滑。
6. `breathiness` 全曲 0.0；`velocity` 恒 1.0；`gender` 恒 0。
7. 项目音素 ID 表与声线库同源（同一文件），不存在分叉；149 条目 / 120 唯一 ID / 29 个跨语言共用 ID（设计如此）。
8. f0 曲线上无零值段；尾部 f0 置 0 的分支永不触发。
9. 源码版本与 Step3 一致（29772 B / 554 行），未被改动。

### B 类：高可信推测

1. 条件输入（f0 常数方波 / voicing 三档阶梯 / breathiness 全 0）与 `dsconfig.yaml` 声明的 `use_*_embed=true` 不匹配，是「刺耳 / 不自然」的主要嫌疑。
2. `durations` 与 slot 同源 → 模型输出长度被钉死，无法产生自然的元音收尾。

### C 类：低可信推测

1. `phonemize.py` 的极简 YAML 解析器在复杂 YAML 上会失败（本曲未触发）。

### D 类：未验证问题

1. `durations` 在 acoustic 内部的确切语义（帧 / 其它）——**需 E1 或上游文档**。
2. 声学模型对常数 f0、三档 voicing 的容错度 —— 需单变量渲染实验。
3. `breathiness` 是否有实际作用 —— 需把某个值改为非 0 的实验。

## 七、与 Stage3 Step3 报告的对照

| 项目 | Step3 说法 | 本次 E0/E2/E3 结论 |
|---|---|---|
| `durations` 与 slot 同源 | 疑点（推测） | **A 类确认**：`sum(durations) ≡ n_frames ≡ slot` |
| `breathiness` 全 0 | 已确认 | **A 类确认** |
| `voicing` 阶梯 | 已确认 | **A 类确认**，且明确了三档取值 |
| f0 常数方波 | 已确认 | **A 类确认**，并新增「`_f0_from_notes` 是死代码」 |
| 音素表是否分叉 | 未检查 | **A 类确认：同源，无分叉** |
| 尾部 f0=0 逻辑 | Step2 提到「修过 86Hz 嗡鸣」 | **A 类确认：该分支 `sil` 恒为 0，永不触发** |

## 八、下一阶段建议（仅建议）

**P0（零渲染，可立即做）**：待内存回到 1.5 GB 以上再补 E1（只读 ONNX 图，读 input/output 名称与 `CumSum`/`Expand` 节点）。可先关掉不需要的程序（**需用户同意**）以腾出内存。

**P1（单次渲染，需批准）**：单变量实验 A —— **只给 f0 加 5.5 Hz / ±15 cents 颤音**，其余全部不动，对比「刺耳」是否变化。

**P2（单次渲染，需批准）**：单变量实验 B —— **只把 `voicing` 由阶梯改为平滑过渡**（例如线性斜坡），其余不动。

**P3（单次渲染，需批准）**：单变量实验 C —— **只把 `breathiness` 从 0.0 改为 0.1**，其余不动。

**明确不建议**：盲目 EQ / 压缩 / 高通、延长交叉淡化（已冻结）、一次改多个参数、长音频或多轮批量渲染。

## 九、本阶段未执行事项

- 未修改任何源码（`src\` 下文件时间戳未变）
- 未渲染音频、未运行模型推理、未创建 ONNX Session
- 未安装/下载任何东西
- 未修改 `E:\svs`
- 未关闭任何进程
- E1 因内存门槛跳过

## 十、安全与权限遵守记录

| 项 | 状态 |
|---|---|
| 修改源码 | 否 |
| 修改声线库 | 否（只读） |
| 创建 ONNX Session | 否 |
| 运行推理 | 否 |
| 渲染音频 | 否 |
| 安装/下载 | 否 |
| 关闭进程 | 否 |
| 高负载任务 | 否 |

## 附：可直接粘贴到对话的完整摘要

（见对话正文，本文件与对话正文内容一致）