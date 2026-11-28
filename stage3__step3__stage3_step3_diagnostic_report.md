# SVS-Agent Stage 3 Step 3 —— 静态诊断报告

> **项目**：SVS-Agent ｜ 工作目录 `C:\Users\730\.dsh\dsh_orb\svs-research`
> **阶段**：Stage 3 第三步（纯静态审查 · 诊断 · 打包；**不含**任何修复、渲染、推理、安装）
> **报告生成时间**：2026-11-28（Asia/Shanghai）
> **生成方式**：本报告由 AI 基于**当前磁盘文件**逐项阅读 + 复用**已有诊断 JSON** 汇总而成。
> **能力声明**：AI **没有听过任何音频**，**没有运行任何模型推理**，**没有生成任何新的测量数据**。
> 本报告中所有"数字"只有两种来源：(a) 已有 JSON/TXT/日志里抄出来的；(b) 由这些数字做的**算术推导**（会标明）。
> 凡涉及"听起来怎样"的，一律标注为【推断】/【假设】。

---

## 0. 证据分级（全报告统一使用）

| 标记 | 含义 | 本阶段如何得到 |
|---|---|---|
| **【事实】** | 客观的、可直接核对的磁盘/环境状态 | 文件存在性、字节数、SHA256、行号、配置项取值 |
| **【源码证据】** | 来自当前版本源码的确定结论 | 记录 `文件:行号` + `函数名` + 代码要点 |
| **【历史报告证据】** | 来自此前已落盘报告/JSON 的数值 | **原样转述**，注明来源文件与测量对象；**不为其正确性背书** |
| **【算术推导】** | 由上述两类数字经过加减乘除得出 | 给出算式 |
| **【推测】** | 由证据推出的因果解释，**未被任何实验证实** | 明确列出反证条件 |
| **【假设/未验证】** | 目前无法取证，需要新渲染或试听才能判定 | 列出验证方式 |

**本阶段明确不做的事**：不重新运行推理、不渲染、不试听、不修改源码、不安装/下载、不改声线库、不关闭任何应用/进程。

---

## 1. 项目当前状态【事实】

### 1.1 目录与体量

| 目录/文件 | 状态 |
|---|---|
| `src\` | 14 个文件（12 个 `.py` + `song.json` + `__pycache__` 5 个 `.pyc`），当前源码版本 |
| `out\` | 4 个正式 WAV（3 个歌声 + 1 个 mock 正弦）+ 18 个 Phase-2 日志 JSON + 验证器自检 |
| `stage3\` | 第一步审计产物（10 个脚本/数据）、`step2\`（第二步产物）、`stage3_step2_backup\`、`stage3_step2_backup_2\`、`review_package\`（第一步打包副本）、`SVS-Agent_Stage3_Review.zip` |
| 项目根 | `报告.md`（阶段 1）、`阶段2报告.md`、`audio_diagnosis.md`（Stage3 第一步） |
| `E:\svs\` | 只读声线库 + 声码器（**本阶段仅读取 yaml/json 文本，未打开 .onnx 权重**） |

### 1.2 关键文件的当前版本指纹【事实】

| 文件 | 字节 | 行数 | SHA256（前 32） | 含义 |
|---|---|---|---|---|
| `src\engines.py` | **29772** | **554** | `072839F2DB4F6EE7002337E058A3D42F` | **当前生效版本**（含 Step2 的电平修复 + 交界淡化 + 取整修正） |
| `stage3\stage3_step2_backup_2\src\engines.py` | 24190 | 489 | `4313A9F85C3AA719842194E69095D2CE` | Step2 **修改前**版本（已含 Step1 电平修复） |
| `stage3\review_package\src\engines.py` | 22116 | 471 | `C3F99068321F421B012A77C6726FCBA3` | **Stage3 第一步**打包副本（**更旧**，不得当作当前版本） |

> ⚠️ **注意版本陷阱**：`stage3\review_package\` 与 `stage3\SVS-Agent_Stage3_Review.zip` 里保存的 `engines.py` 是 **22116 字节**的"第一步"副本。任何引用该副本行号的结论都**只代表第一步**，与当前 554 行版本不一致。本报告**一律以 29772 字节版本为准**。

### 1.3 音频产物的当前状态【事实】

| 文件 | 字节 | SHA256（前 32） | 生成说明 |
|---|---|---|---|
| `out\面包会有的_steps40_short.wav` | 330796 | `EDCA87FDFDD7FFB07E862FBA1F44F6AC` | Stage2 基准（旧电平规则，steps=40） |
| `out\面包会有的_steps40_温和版.wav` | 330796 | `51625C9A26DC709715DE8E0CEA1A17EE` | 用户手工 ×0.20471 纯增益版 |
| `out\面包会有的_steps8_short.wav` | 330796 | `FFEB089F5D72619F363E94781D235B53` | steps=8 基准 |
| `stage3\step2\render_once\s3s2_fixed_steps20_5notes.wav` | 330796 | `248F68198BC2935D4C90D65BD65822B1` | **Stage3 Step2 唯一一次修复后渲染**（steps=20） |
| `stage3\step2\s3s2_fixed_steps20_舒适版.wav` | 330796 | `E03BC173460A3B983D67E316EAE31A81` | 用户/上一轮产生的"舒适版"（**无引擎源码改动**，应为纯后处理） |
| `stage3\step2\p01_offline_from_steps40.wav` | 330796 | `478395FE90795A87344EEF813F8FD7DE` | P0-1 离线等价验证产物（对基准施加新电平规则） |

> **所有音频文件与第一步清单哈希一致，本阶段未改动任何音频**（字节数与时间戳见 `manifest_current.json`）。

### 1.4 用户已确认的听感事实【事实（用户陈述）】

用户在 Step2 之后**实际试听**并确认：修复后音频**仍存在轰鸣、刺耳、音色不自然、音量跳变**；交界断裂问题已不再是主要问题；音高可接受；末尾无截断。

> 这条是本报告**权重最高的证据**：它直接否定了"电平修复 + 1 帧交界淡化就能解决音质"的假设。

---

## 2. 本阶段检查范围

| # | 检查项 | 方法 | 结果落点 |
|---|---|---|---|
| A | 数据流图（song.json → 音素 → mel → wav） | 通读 `engines.py` / `phonemize.py` / `song.json` | §5 |
| B | Acoustic Model 调用契约 | 读 `render()` 的 `feed` 构造；读 `dsconfig.yaml`；读 `phonemes.json`/`languages.json` | §6 |
| C | Vocoder 调用契约 | 读 `sv.run(...)`；读 `vocoder_io.json`；读 `E:\svs\vocoder.yaml` | §7 |
| D | 两者兼容性（mel/f0 通道数、hop、采样率、mel 参数） | 逐项比对 8 个参数 | §8 |
| E | Mel 数据与时间轴 | 读 `start/slot/end/total_frames/ncut` 全部取整逻辑 + Step2 渲染报告 | §9 |
| F | 逐音符独立生成结构性分析 | 读 render 循环；复用 `xf_applied_check.json` 的 mel 长度 | §10 |
| G | `dsdur` / `dsvariance` / `dspitch` 静态检查 | 读三个 `dsconfig.yaml` + 判读"未接入"的代码事实 | §11 |
| H | 四类听感候选根因排序 | 交叉引用 §5–§11 | §12–§15 |
| I | 历史数据一致性复核 | 逐文件比对 1–4 kHz 等口径 | §16 |
| J | 资源与安全检查 | 目录/哈希/环境变量扫描 | §18 |

---

## 3. 本阶段未执行事项（逐条声明）

| 动作 | 是否执行 |
|---|---|
| 修改任何源码（含 `src\engines.py`） | **否** |
| 重新渲染 / 生成 WAV | **否** |
| 运行模型推理（onnxruntime `InferenceSession` / `.run`） | **否**（**没有打开任何 `.onnx` 文件**） |
| 安装 / 升级 / 卸载任何 Python 包 | **否** |
| 下载任何文件 / 联网 | **否** |
| 修改声线库 `E:\svs\qixuan\...` 或声码器 | **否**（只读文本文件） |
| 关闭/终止任何应用或进程 | **否**（仅查询 `Get-Process -Name python`，返回空） |
| 试听音频 | **否**（AI 无法听音） |
| 高负载分析（FFT/自相关/大批量 numpy） | **否**。本阶段唯一的"计算"是 `Get-FileHash`（86 个文件 SHA256）与几个 KB 级文本解析 |

> 本阶段第一次尝试**并行读取了 `dsdict-zh.yaml`（14 MB）做正则搜索**，导致两次 PowerShell 作业挂起并被后台化。这两个作业**已自然结束（只读、无输出）**，未杀进程、未修改任何文件。后续改为**只读前 N 行**（`-TotalCount`）的轻量方式。

---

## 4. 当前源码版本与文件清单

### 4.1 `src\` 文件清单（当前版本）【事实】

| 文件 | 字节 | 角色 | 本阶段是否读取 |
|---|---|---|---|
| `src\engines.py` | 29772 | **核心引擎**：`DiffSingerEngine.render()` / `_write_wav()` / `note_plan()` / `_alloc()` / `_f0_from_notes()` | **全文逐行** |
| `src\phonemize.py` | 4608 | 歌词 → 拼音 → 音素 → 音素 ID | **全文逐行** |
| `src\song.json` | 1527 | 唯一真相源（5 音符 / 80 BPM / 3.75 s） | **全文** |
| `src\run_stage2_test.py` | 5826 | 逐音符渲染 + 内存保护驱动 | 全文 |
| `src\render_smoke.py` | 4368 | 全链路冒烟（未在本阶段运行） | 未读（与诊断无关的调度脚本） |
| `src\audio_metrics.py` | 9686 | 客观指标（Step1 已指出 4 条判据缺陷，见 `audio_diagnosis.md` §4.7） | 未读 |
| `src\song2midi.py` / `song2ustx.py` / `validate_song.py` / `verify_song_json.py` / `check_routes.py` / `selfcheck_ae.py` | — | 数据层/路由自检，**不参与声音生成** | 未读（不纳入诊断证据） |

### 4.2 当前源码的关键结构（`src\engines.py`）【源码证据】

| 位置 | 对象 | 要点 |
|---|---|---|
| L33–L41 | 常量 | `VB_ROOT`、`ACOUSTIC`、`VOCODER=r"E:\svs\vocoder_2025.02.onnx"`、`DEFAULT_SR=44100`、`HOP=512` |
| L68–L79 | `_make_sessions()` | 只建 **acoustic + vocoder** 两个 session；`intra_op=threads, inter_op=1`、`enable_mem_pattern=False`、`enable_cpu_mem_arena=False` |
| L82–L91 | `COND_LAYOUT="T"` 注释块 | 记录"条件数组长度须 == token 数"的 T×F 缺陷，是逐音符架构的由来 |
| L103–L104 | `PEAK_CEILING_DBFS=-1.0` → `0.891251` | Step2 电平上限 |
| L107–L140 | `_write_wav()` | isfinite 检查 → 去 DC → 超限才单次缩放 → clip → s16 写出 |
| L143–L157 | `_f0_from_notes()` | per-frame f0 生成器，**在 `render()` 中从未被调用（死代码）** |
| L169–L192 | `DiffSingerEngine.__init__ / capabilities()` | `modelsUnused: ["dur","linguistic","pitch","variance"]` 自述 |
| L200–L207 | `_alloc()` | 辅音固定帧数 |
| L210–L239 | `note_plan()` | 单音符 tokens / durations / f0 / voicing / 各类条件 |
| L241–L257 | `plan()` | 静态规划（不跑模型） |
| L259–L445 | `render()` | **主流程**（循环 L285–L403；拼接 L350–L387；裁剪 L405–L410；声码器 L411–L413） |

---

## 5. 完整数据流图

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ [1] src\song.json  (5 音符: 面/包/会/有/的, midi 67/64/62/60/62, t0=0/0.75/…/3.0, dur=0.75) │
└───────────────┬──────────────────────────────────────────────────────────────┘
                │ engines.render(song)            L526–L550
                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ [2] phonemize.song_syllables(song)                       phonemize.py L99–L107 │
│     字典来源: dsdict-zh.yaml 的 entries 段（只解析 `- grapheme:` / phonemes 列表） │
│              手工极简解析器 _load_minimal_dsdict   L24–L43                    │
│     pypinyin.lazy_pinyin(单字) → 拼音(无调)          L64–L78                  │
└───────────────┬──────────────────────────────────────────────────────────────┘
                │  事实：5 字 → 10 个音素（每字 1 辅音 + 1 元音），missing=0
                │  （zh/m+zh/ian, zh/b+zh/ao, zh/h+zh/ui, zh/y+zh/iu, zh/d+zh/e）
                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ [3] 音素符号 → 整数 ID：读 0101_qixuan_muon1_acoustic.phonemes.json          │
│     （注意：这是 **acoustic 模型自己的表**；dsdur/dsvariance/dspitch 各有一份） │
│     语言 ID：zh = 3（languages.json）                                         │
└───────────────┬──────────────────────────────────────────────────────────────┘
                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ [4] DiffSingerEngine.note_plan()                    engines.py L210–L239     │
│     n_frames = round(0.75 × 86.1328) = 65                                     │
│     cons, vowel = _alloc(phon, 65) → (5, 60)   ← 辅音 **硬编码 5 帧** L205–L207│
│     durations = [5, 60]                                                       │
│     f0       = [hz, hz]      ← **每个 token 一个标量，之后被常数铺满**         │
│     voicing  = [0.0/0.55, 1.0]  ← 按音素尾部查表 L221–L229                    │
│     breathiness/velocity/gender = 常数                                        │
└───────────────┬──────────────────────────────────────────────────────────────┘
                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ [5] render() 逐音符循环（**每个音符一次独立前向**）  L285–L403               │
│     feed = { tokens[1,T], languages[1,T], durations[1,T],                     │
│              f0[1,65] 常数,  breathiness[1,65] 常数,                          │
│              voicing[1,65] 两段阶梯,  gender[1,65] 常数,                      │
│              velocity[1,65] 常数,  depth(0.6), steps(N) }                     │
│     ↓  sa.run(["mel"], feed)                                                  │
│     mel = [1, mf, 128]；keep = min(mf, 65)；f0_seg = full(keep, hz)           │
└───────────────┬──────────────────────────────────────────────────────────────┘
                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ [6] 时间轴拼接  mel_all / f0_all  (total_frames 初值 = ceil(3.75×86.1328)+1 = 324)  │
│     start = round(t0×fps)   slot = round(dur×fps)   end = start + keep        │
│     if 帧级重叠: 前 n_overlap 帧升余弦混合 → 记录 xf_applied                    │
│     else:        mel_all[start:end] = mel_n（**整块硬覆盖**）                  │
└───────────────┬──────────────────────────────────────────────────────────────┘
                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ [7] 尾部裁剪（tail_trim=True）：ncut = ceil(3.75×86.1328 - 1e-6) = 323       │
│     mel_all[:323] / f0_all[:323]                                               │
└───────────────┬──────────────────────────────────────────────────────────────┘
                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ [8] 声码器：sv.run({"mel":[1,323,128], "f0":[1,323]}) → waveform[1, 165376]   │
│     （输入名 "mel"/"f0"，输出名 "waveform"，见 vocoder_io.json）               │
└───────────────┬──────────────────────────────────────────────────────────────┘
                ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ [9] _write_wav()：isfinite → 去 DC → 超 0.891251 才缩放 → clip → s16 WAV        │
└───────────────┬──────────────────────────────────────────────────────────────┘
                ▼
           out\...wav  (165376 样本 = 3.750023 s)
```

**数据流上与本阶段诊断有关的三处"断点"**【源码证据】：

1. **`f0` 在整条链上只有一个标量**：`note_plan` 的 `f0` 列表只用于取 `npn["f0"][0]`（L305、L332），随后 `np.full((1, mf_exp), hz)` 铺成方波（L310）。**没有任何音高曲线、没有滑音、没有颤音**。
2. **跨音符上下文完全缺失**：`[5]` 的每一次前向只包含一个音符的 token，模型"不知道"下一个音是什么。
3. **模型只用到 2 个（acoustic + vocoder）**，`dsdur / dsvariance / dspitch` 三个模型**在代码里从未被 `InferenceSession` 打开**（grep 仅命中注释与 capabilities 字符串）。

---

## 6. Acoustic Model 检查结果

### 6.1 模型与配置【事实 / 源码证据】

| 项 | 值 | 来源 |
|---|---|---|
| 文件 | `E:\svs\qixuan\Qixuan_v2.7.0_DiffSinger_OpenUtau\0101_qixuan_muon1_acoustic.qixuan.onnx` | `engines.py` L34 |
| 字节数 | **2.8 亿字节级**（实测 279,965,524 B），未打开权重 | 目录列表 |
| 输入（代码实际喂的） | `tokens / languages / durations / f0 / breathiness / voicing / gender / velocity / depth / steps` | `engines.py` L306–L317 |
| 输出 | `mel`（代码 `self.sa.run(["mel"], feed)`） | `engines.py` L326 |
| `dsconfig.yaml` | `hidden_size=384`、`use_lang_id=true`、`use_key_shift_embed=true`、`use_speed_embed=true`、**`use_energy_embed=false`**、**`use_breathiness_embed=true`**、`use_voicing_embed=true`、**`use_tension_embed=false`**、`use_continuous_acceleration=true`、`use_variable_depth=true`、`max_depth=0.6`、sr=44100、hop=512、win=2048、n_mels=128、mel 40–16000 Hz / base e / slaney | `dsconfig.yaml`（只读） |
| 音素表 | 149 个符号（AP=1, SP=4, zh/*, en/*, ja/*） | `phonemes.json` |
| 语言表 | `{en:1, ja:2, zh:3}` | `languages.json` |

### 6.2 🔴 关键检查：`durations` 到底是**音素时长**还是**帧时长**？【推测 · 高优先级未验证】

这是本轮静态诊断最重要的**新发现（疑点）**。

**代码事实**【源码证据】：

```
engines.py L210–L239  note_plan():
    n_frames = max(3, int(round(note["dur"] * fps)))      # 0.75 s → 65 帧
    cons, vowel = _alloc(phon, n_frames)                  # → (5, 60)  ← **单位是帧**
    "durations": [cons] + [vowel] * (ntok - 1)            # → [5, 60]
engines.py L299–L309  render():
    durs_row = list(npn["durations"])
    mf_exp   = int(sum(durs_row))                         # → 65
    "durations": np.array([durs_row], np.int64)           # ← 直接喂给模型
    "f0" / "breathiness" / "voicing" / "gender" / "velocity" 全部 np.full((1, mf_exp), ...)
engines.py L320–L325  voicing 按 durs_row 的**帧边界**分两段
```

也就是说：代码**假定** `durations` 的语义是**帧数**，并用"帧数的累加和"作为条件数组长度 `F`。

**配置事实**【事实/历史报告证据】：

- `dsdur\dsconfig.yaml` 要求 `sample_rate: 44100`、`hop_size: 512` —— 这是 **DiffSinger 软件栈**里 `predict_dur: true`、**dur 模型输出"音素帧数"**的典型配置。
- 在 DiffSinger（openvpi）上游实现中，`DSConfig` 的 `hop_size` 正是把 **dur 模型输出的 ph_dur（单位帧）** 展开成 **f0/variance 的逐帧曲线**所用的换算量；即：**`durations` 输入 acoustic 模型时是"帧"，而 dur 模型自己输出也是"帧"**。
- 本项目**没有接入 dur 模型**，因此 `durations` 是**自造的启发式** —— 这一步本身不构成错误（DiffSinger 也允许外部给时长）。
- **但**：`_alloc()` 给的是 `[5, 60]`（55 ms 辅音 + 695 ms 元音），而 `fps=86.1328`；于是 `F = 65` 恰好等于 `slot → 无 rest 尾`。

**疑点所在**：`mf_exp = sum(durations) = 65`，而 `slot = round(dur×fps) = 65`。**两者"碰巧"相等**，是因为作者**先算 slot、再把 slot 切成两段**。这就意味着：

> **如果 `durations` 的真实语义是"音素帧数"，那么"音符的 mel 总长"必然等于 `sum(durations)`，而这被人工强行钉成了 `round(note.dur×fps)`。** 这样 A 模型的输出长度就**不可能**反映真实的发音时长——它永远等于音符时长，自然**没有 rest 尾**。

**旁证（不是证明）**【源码证据 + 历史报告证据】：

- Step2 报告 §5 记录：`keep_full=65`、`melFrames=65` → **模型输出严格等于 slot**，5 个音符全部如此（`xf_applied_check.json` 的 `melShapes` 全部为 `[65,128]`）。若 `durations` 语义是"帧"且声学模型按 SD（speaker-dependent）时长自由展开，长度随音素内容变化才是常态。
- Step1 报告 §4.1 C8 记录："**没有处理模型在应唱区间内自己产出的静音帧**"（2.241 s 有 −30.4 dBFS 空洞）。**如果**模型内部真的把"应唱区间"当成了 rest（例如 SP/AP 帧），那正是"模型以为已经结束"的表现。

**反证条件 / 如何证伪**（都不需要渲染）：

1. 读 `dsdur` 模型 ONNX 的 **输出名与输出维度**（若输出 `ph_dur` 且注释为 frame 单位 → 支持"帧"语义）；
2. 读 `acoustic` ONNX 的计算图，看是否存在 `Expand / CumSum / 将 durations 转成 frame-level mask` 的节点；
3. 查 DiffSinger 官方文本前端 `token_dur2ph_dur` / `ph_dur → frame` 的换算代码（**需要联网或本地有 DiffSinger 源码，本阶段未做**）。

> **结论**：本条我**只能给到"疑点"**，**不能**断言"`durations` 单位错了"。但它确实是"模型不知道音符有多长 / 元音收尾不自然"的最直接候选解释之一，**应该进第一批实验**（见 §19 实验 E1：只读 ONNX 图，零渲染）。

### 6.3 Acoustic 调用层面的其它检查

| # | 检查项 | 结论 | 证据 |
|---|---|---|---|
| A1 | 条件数组长度 == token 数（T==F） | **代码强制满足**：`mf_exp = sum(durations)`，`ntok = len(phonemes)`，而 `durations` 长度 = ntok；`F` 与 `T` **不必相等**，但 `T×F` 缺陷在此架构下**不被触发**（每次前向只有 1 个音符） | L298–L325；`route_check.json` 的 `trap` 记录对应旧问题 |
| A2 | `voicing` 曲线 | **只有两种取值**：清辅音 `0.0`（或鼻音 0.55）、元音/其它 `1.0`。阶梯状，**无平滑过渡** | L221–L229，L319–L325 |
| A3 | `breathiness` | `np.full(mf_exp, note.get("breath",0.0))` → 全曲 `0.0`（song.json 的 `breath` 全为 0） | L234，`song.json` L24–L28 |
| A4 | `velocity` | `note.get("vel",1.0)=1.0` → 常数 | L230, L314 |
| A5 | `gender` | `note.get("gender", self.gender)=0.0` → 常数 | L236, L313 |
| A6 | `tension` / `energy` | `dsconfig` 声明 **不使用**（`use_tension_embed=false`, `use_energy_embed=false`），代码也**没喂** → **一致，非缺陷** | `dsconfig.yaml` L19–L24 |
| A7 | `depth` / `steps` | `depth=0.6`（= `max_depth` 上限）、`steps` 由调用方指定 | L315–L316 |
| A8 | `languages` | 恒为 `3`（zh），**逐 token 重复**；混合语言歌词时不支持 | L263, L308 |
| A9 | 音符内 f0 方波 | `np.full((1, mf_exp), hz)` —— **无起音、无滑音、无颤音、无音高漂移** | L310 |
| A10 | 片段内 rest 处理 | 只处理"模型多出来的尾部帧"（`sil = keep - keep_full`，`f0_seg[...]=0`）；**模型在自己应唱区里产出的静音帧没有任何处理** | L328–L337 |
| A11 | `_f0_from_notes()` | **死代码**：定义了但 `render()` 未调用 | L143–L157，全文件再无引用 |

---

## 7. Vocoder 检查结果

### 7.1 调用契约【事实 / 源码证据】

| 项 | 值 | 来源 |
|---|---|---|
| 文件 | `E:\svs\vocoder_2025.02.onnx`（56,616,643 B，producer `pytorch 1.13.1`，opset `ai.onnx:15`） | `stage3\vocoder_io.json` |
| 输入 1 | `mel`，dims `[1,"n_frames",128]`，FLOAT | 同上 |
| 输入 2 | `f0`，dims `[1,"n_frames"]`，FLOAT | 同上 |
| 输出 | `waveform`，dims `[1,"n_samples"]`，FLOAT | 同上 |
| 代码调用 | `self.sv.run(None, {"mel": mel_all.reshape(1,-1,128), "f0": f0_all.reshape(1,-1)})` | `engines.py` L412–L413 |
| 配套 yaml | `name: pc_nsf_hifigan_44.1k_hop512_128bin_2025.02`；sr 44100、hop 512、win 2048、fft 2048、mel 128、fmin 40、fmax 16000、base e、scale slaney、**`pitch_controllable: true`** | `E:\svs\vocoder.yaml` |
| 结构（图节点） | `mel → /Transpose`；`f0 → /generator/Unsqueeze` —— 与 pc_nsf_hifigan 的"pitch_controllable"分支一致 | `vocoder_io.json` |

### 7.2 关键语义：`f0 == 0` 意味着什么【历史报告证据 + 推测】

- `E:\svs\vocoder.yaml` 明确 `pitch_controllable: true`。`stage3\vocoder_io.json` 的图结构显示 `f0` 先被 `Unsqueeze` 后进入 `/generator`。
- **【历史报告证据】** `阶段2报告.md` §3.2 记录了一次实测：**"mel 尾部 rest 帧给 f0=0 → 声码器产生 86.1 Hz 稳定嗡鸣"**（86.1 Hz = 44100/512 = **正好一个 hop 频率**）。当时的规避方式是"新音符从起始帧整块覆盖旧内容（含 rest 尾）"。
- **【源码证据】** 当前代码保留了这个规避：L336–L337 在 `sil>0` 时把尾部帧 `f0=0`；`阶段2报告` 的结论是"静止 f0 会让 pc_nsf_hifigan 以 hop 频率强行谐波激励"。
- **【推测】** 因此在当前链路上，"任何长度为 N 的连续 `f0==0` 段"都可能产生 **86.13 Hz 及其谐波**的能量。这是一条**可被静态核对**的风险通道（用已有 `perframe.txt` 的 `lo200` 列 + `deep_steps40.json` 的 `lowbandEnvelope`），见 §12 轰鸣候选 R2。

**但必须诚实说明**：`阶段2报告` 的 86 Hz 记录是**旧版拼接（rest 尾导致）**下的观测；**当前版本 `keep_full == melFrames == 65`，理论上没有 rest 尾**，所以"86 Hz 嗡鸣"**不应简单套用到当前音频**。当前音频里是否存在等长的 `f0==0` 段，**需要逐帧核对 `f0_all`**——而 `f0_all` **没有落盘**（渲染报告只记了 `melFrames/f0Frames`，没记 f0 曲线）。→ **这是本报告需要明确写"无法核实"的一项**。

### 7.3 Vocoder 侧的其它检查

| # | 检查项 | 结论 |
|---|---|---|
| V1 | 输入形状 | `[1,323,128]` / `[1,323]` —— 与声明一致【源码证据】 |
| V2 | f0 是否经过任何平滑/插值 | **没有**。逐帧阶梯（每个音符一段常数，交界处 1 帧切换）【源码证据 L332–L337, L368–L374】 |
| V3 | mel 是否归一化到声码器训练分布 | **没有任何处理**，mel 原样送入【源码证据 L411–L413】 |
| V4 | 输出长度 | 165376 = 323 × 512，**逐帧整数倍，无补零/无裁切**【历史报告证据 `render_summary.json`】 |
| V5 | mel 的 dB 刻度是否与声码器匹配 | **无法静态核实**。声码器 yaml 给了 `mel_base: e`、`mel_scale: slaney`、fmin/fmax，但**没有**说明"输入 mel 应先被截断到 [-12,+2] 或 ÷LN10"等实现细节。代码假设 acoustic 输出**直接可喂**（Step2 渲染能看到合理电平，暗示大体一致，但**未证明**） |

---

## 8. Acoustic Model 与 Vocoder 兼容性检查结果

| # | 参数 | Acoustic (`dsconfig.yaml`) | Vocoder (`vocoder.yaml` / `vocoder_io.json`) | 代码 (`engines.py`) | 判定 |
|---|---|---|---|---|---|
| K1 | sample_rate | 44100 | 44100 | `DEFAULT_SR=44100` | ✅ 一致 |
| K2 | hop_size | 512 | 512 | `HOP=512` | ✅ 一致 |
| K3 | win_size / fft_size | 2048 / 2048 | 2048 / 2048 | 未使用（不自己做 STFT） | ✅ 一致 |
| K4 | num_mel_bins | 128 | 128 | `np.zeros((total_frames,128))`、`reshape(1,-1,128)` | ✅ 一致 |
| K5 | mel_fmin / mel_fmax | 40 / 16000 | 40 / 16000 | 未涉及 | ✅ 一致 |
| K6 | mel_base / mel_scale | e / slaney | e / slaney | 未涉及 | ✅ 一致 |
| K7 | f0 通道数 | 1（逐帧） | 1（逐帧 `[1,n_frames]`） | `f0_all.reshape(1,-1)` | ✅ 一致 |
| K8 | mel 帧数 ↔ f0 帧数 | 应相等 | 同形状 `n_frames` | `mel_all` 与 `f0_all` 同步裁剪（L409–L410），渲染日志 `melFrames==f0Frames==323` | ✅ 一致 |
| K9 | 声线 ↔ 声码器配套 | `dsconfig.vocoder: pc_nsf_hifigan_44.1k_hop512_128bin_2025.02` | `name: pc_nsf_hifigan_44.1k_hop512_128bin_2025.02` | — | ✅ **完全同一张** |
| K10 | N 个音素符号 ID | 149 个（acoustic 表） | 无关 | `phonemize` 用 acoustic 表 | ✅ 自洽 |
| K11 | 语言 ID 一致性 | acoustic `{en1,ja2,zh3}`；dur/var/pitch 各有一份 `languages.json`（39 B，未展开逐项核验） | — | 只用 `zh=3` | ⚠️ 仅当前音频（纯中文）可认为安全 |
| K12 | pitch_controllable 语义 | 声码器接受 `f0` | `pitch_controllable: true` + `f0` 输入 | 送常数方波 f0 | ✅ 形状兼容，⚠️ **语义风险**（见 §7.2） |

> **小结（兼容性）**：**通道/采样率/mel 参数/声码器配套 100% 自洽**，没有发现"形状不匹配"类硬错误。
> **但"参数自洽"≠"数值合理"**：mel 的数值刻度、f0 的语义（连续 vs 阶梯、是否 0 表示无声）**无法用静态检查证明**，只能列为未验证项。

---

## 9. Mel 数据与时间轴检查结果

### 9.1 取整链【源码证据】

| 位置 | 代码 | 本曲数值 |
|---|---|---|
| L273 | `total_frames = int(np.ceil(end_sec*fps - 1e-6)) + 1` | `ceil(322.998)+1 = 323+1 = **324**` |
| L340 | `start = int(round(t0*fps))` | 0 / 65 / **129** / 194 / **258** |
| L341 | `slot = int(round(dur*fps))` | 65 / 65 / 65 / 65 / 65 |
| L345 | `end = start + mel_n.shape[0]` | 65 / 130 / **194** / 259 / **323** |
| L399 | `prev_end_slot = start + slot` | 65 / 130 / 194 / 259 |
| L408 | `ncut = int(np.ceil(end_sec*fps - 1e-6))` | **323** |

### 9.2 逐音符时间轴表【历史报告证据 `stage3\step2\render_once\render_summary.json`】

| 音符 | 歌词 | midi | t0 | start `round(t0×86.1328)` | `ceil` | slot | mel 实产 | end | 与上一音符的逻辑终点 | gap | 实际淡化 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 面 | 67 | 0.00 | 0 | 0 | 65 | 65 | 65 | — | — | — |
| 2 | 包 | 64 | 0.75 | 65 | 65 | 65 | 65 | 130 | 65 | 0 | 0（硬接） |
| 3 | 会 | 62 | 1.50 | **129** | **130** | 65 | 65 | 194 | 130 | **−1** | 1 帧（0.5/0.5） |
| 4 | 有 | 60 | 2.25 | 194 | 194 | 65 | 65 | 259 | 194 | 0 | 0（硬接） |
| 5 | 的 | 62 | 3.00 | **258** | **259** | 65 | 65 | 323 | 259 | **−1** | 1 帧（0.5/0.5） |

**【算术推导】** `0.75×86.1328=64.5996`、`1.5×86.1328=129.199`、`2.25×86.1328=193.799`、`3.0×86.1328=258.398`、`3.75×86.1328=322.998`。
四舍五入时 `.5` 以下向下 → 音符 2 的 slot 也取 65（`64.5996→65`），于是 `prev_end_slot` 与 `start` 交替"对齐/错 1 帧"。

### 9.3 检查结论

| # | 检查项 | 结论 |
|---|---|---|
| T1 | mel 帧数 == f0 帧数 | ✅ 323 == 323 |
| T2 | 声码器样本 == mel 帧 × hop | ✅ 165376 == 323×512（`vocoderMinusMelHop=0`） |
| T3 | WAV 样本 == 声码器样本 | ✅ 165376（`_write_wav` 不裁） |
| T4 | 时长 | 165376/44100 = **3.750023 s**，`end_sec=3.75` → ✅ |
| T5 | 帧级空洞（gap>0） | **无**（4 个 gap ∈ {0,−1}） |
| T6 | 尾部截断 | **无**：第 5 音符 `end=323`，`ncut=323`，末帧完整 |
| T7 | `total_frames` 初值 324 vs 实际用 323 | 正常：末尾一位是预分配余量，`ncut` 收敛 |
| T8 | **音符落点抖动** | ⚠️ **真实存在**：音符 3、5 比"精确时刻"**早 1 帧（11.61 ms）**；音符 1、2、4 落在 0 帧误差。原因：`start` 与 `slot` 各自 `round`，累加产生 ±0.5 帧误差【源码证据 L340–L341, L399】 |
| T9 | 该抖动是否造成断裂 | **不是主因**（用户已确认交界不再是主要问题；Step2 的 1 帧混合也未显著改善） |

> **注意与第一步报告的冲突**：`audio_diagnosis.md` §4.1 C10 曾推断"末尾被截掉 1024 样本"。该推断**已被 Step2 实测推翻**（`round=ceil=323`）。本报告采信 Step2 的实测结果。

---

## 10. 逐音符独立生成结构性分析

### 10.1 结构本身【源码证据】

`render()` 的循环（L285）**每个音符调用一次 `self.sa.run()`**（L326）。这意味着：

| 维度 | 单音符前向内可用信息 | 跨音符本应存在的信息 | 后果（【推测】） |
|---|---|---|---|
| 音高上下文 | 只有本音符的 `midi` | 前后音符的音高关系、滑音、乐句走向 | 每个字起音"孤立"，乐句无方向感 |
| 时长上下文 | 只有本音符 `dur` 与硬编码 5 帧辅音 | 相邻音符的连唱/断奏、气口 | 元音"按结束方式"收尾，接上下一字辅音 |
| 发音/共鸣上下文 | 只有本音符 token | 前一个音节的口型、声门状态 | 每字重新"起嗓"，音色跳变 |
| 包络 | 只有本音符 | 整句的力度曲线 | **每字独立起落 → 10 ms 级包络突变**（与用户"音量跳变"吻合） |

### 10.2 逐音符"结构"的量化（用已有 JSON）

| 数据 | 值 | 来源 | 解读 |
|---|---|---|---|
| 5 个音符实产 mel 长度 | 全部 **65** | `xf_applied_check.json.melShapes` | 与 slot 严格相等 → **没有 rest 尾**，也没有"模型自决时长"的余地 |
| 每个音符 `keep_full` | 全部 65 | `render_summary.json` | 同上 |
| 交界 1（0.75 s）| `prevContentL2`=—（无混合记录）；`envelopeDip` 30.7 dB | `boundary_diagnostics.json` | 前一音符收尾 + 后一音符起音的包络凹陷 |
| 交界 2（1.50 s）| `prevContentL2`=51.4 vs `newFrame0L2`=21.4 | `xf_applied_check.json.frames["129"]` | **两段 mel 能量级差 2.4 倍**（51.4/21.4），混合后是"大能量旧尾 + 小能量新首" |
| 交界 4（3.00 s）| `prevContentL2`=50.2 vs `newFrame0L2`=26.1 | 同上 | 同上 |
| 交界 2/4 的 10 ms 包络跳变 | +13.06 dB / +13.87 dB（在边界处） | `boundary_diagnostics.json` | **起音瞬间 +13 dB** |
| 交界 1/3 的 10 ms 包络跳变 | **−17.95 dB**（0.72 s）/ **−17.08 dB**（2.22 s） | 同上 | **收尾瞬间 −18 dB** |

**【推测】** "每字独立起落（−18 dB 收尾 / +13 dB 起音）"是"断裂感/顿挫"在客观上唯一一致的对应物。即使把 1 帧混合生效，也**只改变边界那一帧的 mel**，**不改变这个 ±15 dB 的包络轮廓**——这与 Step2 §4.5 的判断一致。

### 10.3 结构性的"元音自然度"缺陷【源码证据】

| 项 | 事实 |
|---|---|
| 辅音时长 | **固定 5 帧 = 58 ms**（`_alloc` L205–L207：`round(0.055 × 44100/512) = 4.74 → 5`），**对所有辅音相同** |
| 元音时长 | = `slot − 5`（本曲 60 帧 = 696 ms）—— **长音元音没有任何收缩/释放** |
| `voicing` | 元音段恒 `1.0`（完全浊音），**没有渐入渐出** |
| `breathiness` | 恒 `0.0`（声线库声明 `use_breathiness_embed=true`，即**模型期待 breathiness 有真实曲线**，但拿到的是 0） |
| `gender` | 恒 `0.0` |
| `f0` | 每音符恒定 Hz，**交界处 1 帧内阶跃** |

**【推测】** `breathiness` / `voicing` 两条本应由 `dsvariance` 预测的曲线被"常数/阶梯"替代，而模型**是被训练成吃真实曲线的**（`use_breathiness_embed=true`、`use_voicing_embed=true`）。用分布外的常数输入去驱动一个"期望连续曲线"的条件编码器，**在原理上足以造成音色干扁、刺耳、不自然**。这是当前最强的结构性假设之一。

---

## 11. `dsdur`、`dsvariance`、`dspitch` 静态检查结果

### 11.1 三个模型的配置【事实（只读 yaml）】

| 模型族 | 文件 | 字节 | `hidden_size` | 关键开关 | 与本项目的关系 |
|---|---|---|---|---|---|
| `dsdur` | `0102_qixuan_newdict_dur.qixuan.linguistic.onnx` | 25,409,976 | **256** | `predict_dur:true`, `predict_breathiness:true`, `predict_voicing:true`, `predict_energy:false`, `predict_tension:false`, `use_continuous_acceleration:true` | **未接入** |
| `dsdur` | `0102_qixuan_newdict_dur.qixuan.dur.onnx` | 14,341,523 | — | 输出音素时长 | **未接入** |
| `dsdur` | 另声明 `variance: 0102_qixuan_newdict_dur.qixuan.variance.onnx` | — | — | **该文件在 `dsdur\` 目录中不存在**【事实：目录列表只有 linguistic / dur / dsdict / phonemes / languages / dsconfig】 | 配置引用悬空 |
| `dsvariance` | `0102_qixuan_muon1_multivar.qixuan.linguistic.onnx` | 25,443,762 | **256** | `predict_dur:false`, `predict_breathiness:true`, `predict_voicing:true` | **未接入** |
| `dsvariance` | `0102_qixuan_muon1_multivar.qixuan.variance.onnx` | 23,504,232 | — | 输出逐帧 breathiness/voicing | **未接入** |
| `dspitch` | `0102_qixuan_muon1_pitch.qixuan.linguistic.onnx` | 25,397,794 | **256** | `use_expr:true`, `use_note_rest:true` | **未接入** |
| `dspitch` | `0102_qixuan_muon1_pitch.qixuan.pitch.onnx` | 59,525,074 | — | 输出 base+expr 音高曲线 | **未接入** |

### 11.2 静态检查发现的问题

| # | 发现 | 级别 | 证据 |
|---|---|---|---|
| D1 | **hidden_size 不一致**：acoustic 是 **384**，三个辅助模型的 linguistic 是 **256**。DiffSinger 的链路是 `linguistic → dur → variance/pitch`，encoder 宽度必须与下游匹配；acoustic 的 384 是独立分支，**不影响辅助模型之间的对接**（256→256）。但**跨模型拼接（256 维 linguistic 输出 → 384 维 acoustic）不可直接连通**。 | 设计信息 | 4 份 `dsconfig.yaml` |
| D2 | **`dsdur/dsdict-zh.yaml` 是 13.4 MB**，而项目 `phonemize.py` 用**自研极简解析器**逐行扫描；实测 `entries:` 在第 **294** 行、`symbols:` 段有 **146** 个符号项。极简解析器**只从 `entries:` 之后开始**（L31–L34），因此 `symbols:` 的被误读风险**已被规避**。 | ✅ 非缺陷 | `phonemize.py` L24–L43；实测行号 |
| D3 | **音素 ID 表不止一份**：`0101_qixuan_muon1_acoustic.phonemes.json`（acoustic 用，149 项）、`0102_qixuan_newdict_dur.phonemes.json`、`0102_qixuan_muon1_multivar.phonemes.json`、`0102_qixuan_muon1_pitch.phonemes.json`。四份**字节数不同**（2339 / 2306 / 2339 / 2300）。**接入新模型时必须换成对应表**，否则 ID 错位会产生"发音全乱"（而不是"音色不好"）。 | ⚠️ 未来风险 | 目录列表 |
| D4 | `dspitch` 有 `use_note_rest: true` —— 说明 pitch 模型**显式建模 rest 段**，这与 §6.2 的"durations 语义"疑点**同源**（DiffSinger 的 rest 是由 durations 展开出来的帧）。 | 旁证 | `dspitch\dsconfig.yaml` |
| D5 | `dsvariance/dsdict.yaml` 与 `dspitch/dsdict.yaml` 均为 **4958 B**（同一份），而 `dsdur/dsdict.yaml` 是 **27.6 MB**（= `dsdict-en.yaml` 同尺寸）。说明**不同模型的词典结构不同**，不能共用。 | 信息 | 目录列表 |
| D6 | 三个辅助模型**都**声明 `sample_rate: 44100`、`hop_size: 512` —— 与主链路一致，**未来接入的时间轴换算无冲突** | ✅ | 3 份 yaml |

### 11.3 "未接入"这一事实的量化【源码证据】

- `grep -n "pred_dur|f0_time|pred_f0|breathiness_time|variance|dur_note|ph_dur|note_midi"` 在 `src\` 目录**只命中 2 行**：`engines.py:164`（docstring 说明未接入）与 `engines.py:191`（`modelsUnused` 声明）。
- `_make_sessions()`（L68–L79）**只** `InferenceSession(ACOUSTIC)` 与 `InferenceSession(VOCODER)`。
- ⇒ **【事实】** 当前管线**没有任何一行代码**会打开 `dsdur / dsvariance / dspitch`。

---

## 12. 轰鸣候选根因排序

> ⚠️ 先说结论：**"轰鸣"在 AI 这边无法定性**。用户听到的"轰鸣"可以是
> (a) 真低频/次低频能量；(b) 基频过强导致的"厚/闷/糊"；(c) 低频段的脉冲性冲击（每次交界一次）；(d) 高频失真在听感上被感知为"糊成一团"。
> 本报告只能给出**每条候选的静态证据强度**，无法判断哪条是用户的"轰鸣"。

| 排名 | 候选根因 | 静态证据 | 证据强度 | 能否静态定性 |
|---|---|---|---|---|
| **R1** | **元音段能量全部压在基频上（H1 过强），频谱倾斜过陡 → 听感"厚、闷、糊"** | `deep_steps40.json.harmonicSummary.h2minusH1_dB_median = **−3.1 dB**`；单帧样本 `harmonicProfile` 显示 `h2minusH1_dB` 可达 **−28 dB**（音符 1 起音帧）；全曲最强谱峰就是某个音符的基频附近（`audit_steps40.json.spectrum.strongestLFPeakHz=293.7`，`topSpectralPeaks[0].hz=293.7, relDb=0.0`） | **中—强**（有量化数据） | 否（需要频响/试听对照） |
| **R2** | **`f0==0`（无声帧）被声码器以 hop 频率激励（86.13 Hz 嗡鸣）** | 机制在 `阶段2报告.md` §3.2 有实测记录（86.1 Hz，置信度 0.65）；但目前 `keep_full==melFrames==65` ⇒ **当前版本理论上没有 rest 尾**；**`f0_all` 曲线未落盘** ⇒ 是否存在等长 `f0==0` 段**无法核实** | **弱—中**（机制成立，当前是否触发**未验证**） | 否 |
| **R3** | **每次音符交界的低频台阶/冲击** | `boundary_diagnostics.json.dcStepAtBoundary`：baseline 3.00 s 交界 `step=−0.01294`；修复后 −0.00668；`audio_diagnosis.md` §2.6 记录 DC 局部负峰 −0.03~−0.05；`audio_diagnosis.md` §2.7 记录 0.743 s 处 −41.1 dBFS 单帧凹陷 | **中**（数值存在，但量级 1/44100 秒极短） | 否（可闻性未验证） |
| **R4** | **交界 1/3 的 −18 dB 包络凹陷后接瞬态 → 听感"一顿一轰"** | `boundary_diagnostics.json.envelopeJump_10ms`：0.75 s −17.95 dB、2.25 s −17.08 dB；`envelopeDip` 30.7 / 31.8 dB | **中** | 否 |
| **R5** | **逐音符独立渲染：模型不知道前后音，把每个字都唱成"独立的一次发声"** | §10.1 结构性；mel 能量级差（交界 2/4 `prevContentL2`≈50 vs `newFrame0L2`≈21–26） | **中**（结构确凿，听感映射是推断） | 否 |
| **R6** | 真低频（20–200 Hz）不足或过多 | **已排除**：`audit_steps40.json` → `20-60Hz = 0.009%`、`20-200Hz = 0.045%`、更早还确认**无 50/60/86 Hz 峰** | **强**（可排除） | 是（可排除） |
| **R7** | **DC 偏移** | **已排除**：修复后 DC ≈ 0；且 DC 功率仅 `0.0369%`（`audit_steps40.json.dcPowerPct`） | **强**（可排除） | 是（可排除） |

**排序理由**：R1 有最强的量化支撑（H2−H1 = −3.1 dB 中位，且基频占 1.5% 能量、是**全文件最强峰**）；R2 的**机制**有历史实测，但**在当前版本是否触发不明**；R3/R4 有数值但时间尺度极短（11.6 ms 级），**是否可闻未验证**；R6/R7 可以直接排除。

> **R1 的一个重要细节**：`harmonicSummary.h2minusH1_dB_median = −3.1` 与单帧 `h2minusH1_dB = −28` 相差一个数量级。这**不是矛盾**，而是"中位数 vs 个别帧"的差异（个别帧是起音/清辅音帧，能量极低）。**引用时必须写清是"中位"**。

---

## 13. 刺耳候选根因排序

| 排名 | 候选根因 | 静态证据 | 证据强度 | 能否静态定性 |
|---|---|---|---|---|
| **S1** | **`breathiness` / `voicing` 被常数/二值阶梯替代，而模型声明 `use_breathiness_embed=true` / `use_voicing_embed=true`**（训练分布 vs 推理输入不匹配） | `engines.py` L221–L229（voicing 只取 0/0.55/1.0）、L234（breathiness 恒 0）、L313–L315；`dsconfig.yaml` L19–L24；`dsvariance` 的 `predict_breathiness:true, predict_voicing:true` 明确说明"这两条曲线本应由模型预测" | **中—强**（结构性错配明确） | 否 |
| **S2** | **1–4 kHz 能量占比异常偏高**（人耳最敏感的临场区被填满） | 见 §16 的口径复核：同一口径（`before_after_metrics.json.D_spectrum`，262144 点 FFT，全文件）为 **56.76%（steps40）/ 56.33%（steps20）/ 53.43%（steps8）** | **中**（数值可查，但"偏高"的判断依赖参照） | 否（需与人声参照对比） |
| **S3** | **非谐波能量（"毛/粗糙/颗粒"）** | `deep_steps40.json.harmonicSummary`：`residualPctMedian = 12.9%`、`hnrDbMedian = 8.2 dB`；残差**主要落在 200–800 Hz（84.2%）**、其次 2–4 kHz（11.9%） | **中**（但注意：**单帧 `residualByBandPct` 与"全曲汇总 bandMedian"口径不同**，见 §16.3） | 否 |
| **S4** | **声码器重建误差（mel 未做任何处理直接喂）** | `engines.py` L411–L413 无任何归一/裁剪；`vocoder.yaml` 未说明输入刻度；**无法核实** | **弱**（纯假设） | 否 |
| **S5** | **过零率异常高** | `before_after_metrics.json.D_spectrum.zeroCrossingsPerSec = 3665`（steps40）/ 3487（steps20）；`audio_diagnosis.md` §1 记为"该音域正弦应约 600/s" | **中**（数值可查） | 否（"应有值"是推算） |
| **S6** | **steps=20 的扩散噪声** | `f0_validation.json`：steps40 异常帧 11 → steps20 **25**；`audio_diagnosis.md` §2.2 记录 steps=8 的 1–4 kHz 更挤（53.4% vs 45.8%） | **弱—中**（steps 与异常帧数相关，但与"刺耳"无直接因果证据） | 否 |
| **S7** | 电平过高 | **已排除为主因**：Step2 已降 −1.1 dB，用户仍报告刺耳；且 `loudness_out.txt` 证明 A/B/C 纯增益版的相对频带占比**逐位相同** | **强**（可排除为"根因"） | 是 |
| **S8** | >8 kHz 嘶声 | **可排除**：`audit_steps40.json` → `8000-16000Hz = 0.916%` | **强** | 是 |

**排序理由**：S1 是**唯一"模型被喂错分布"的结构性事实**（不是数值猜测）；S2/S3/S5 是"现象"的量，而不是"原因"；S4 只是假设；S7/S8 可排除。

---

## 14. 音色不自然候选根因排序

| 排名 | 候选根因 | 静态证据 | 证据强度 |
|---|---|---|---|
| **N1** | **每个音符的 f0 是完美方波**（无起音滑音、无颤音、无音高漂移） | `engines.py` L310 `np.full((1, mf_exp), hz)`；L332 `np.full(keep, hz)`；`song.json` 的 `vib/port/fall` 全 0 且**引擎根本不读这几个字段**（L230–L239 只读了 vel/breath/gender） | **强**（源码事实） |
| **N2** | **元音时长恒定 = slot−5，无收缩/释放** | L205–L207 + L232；本曲 5 个音符元音全部 60 帧（696 ms） | **强** |
| **N3** | **辅音时长对所有音素固定 58 ms**（`b` 爆破音、`m` 鼻音、`h` 擦音、`y` 半元音各不同，却同样是 5 帧） | L205–L207；本次 5 个辅音 `zh/m, zh/b, zh/h, zh/y, zh/d` **全部 5 帧** | **强** |
| **N4** | **逐音符独立前向，无乐句上下文** | §10.1 | **强**（结构）/ 弱（听感映射） |
| **N5** | **`voicing` 鼻音给 0.55、其余辅音 0.0、元音 1.0** —— 与模型训练时的真实 voicing 分布不符 | L221–L229 | 中 |
| **N6** | `durations` 单位疑点（§6.2） | 静态推导 | **弱—中（未验证）** |
| **N7** | `gender` 恒 0 且 `use_key_shift_embed` / `use_speed_embed` 的参数**代码里完全没用** | `dsconfig` 声明三个 embed（key_shift/speed/gender），代码只喂 `gender=0`；`song.json` 无调性偏移/速度变化字段 | 中 |

**【算术推导】** 本曲总时长 3.75 s，其中辅音 5×58 ms = **290 ms（7.7%）**，其余全部是元音。**不存在"辅音过长把元音挤掉"**的问题；问题在"辅音形态"而非"比例"。

---

## 15. 音符间断候选根因排序

> 用户已在 Step2 后确认"音符交界是否断裂 **已不是问题**"。本节只做**存档性排序**，供后续复核。

| 排名 | 候选根因 | 静态证据 | 现状 |
|---|---|---|---|
| **B1** | 每个音符"独立起落"（−18 dB 收尾 / +13 dB 起音） | `boundary_diagnostics.json` | **仍存在**（Step2 淡化未触及包络轮廓） |
| **B2** | 交界处 mel 能量级差 2.4 倍 | `xf_applied_check.json.frames` | 仍存在 |
| **B3** | 4 个交界中 2 个硬接（无重叠数据） | `boundary_diagnostics.json.crossfadeApplied`（xf=0 for note 2, 4） | 仍存在（用户已接受） |
| **B4** | `start` 与 `slot` 各自 round 造成 ±0.5 帧抖动 | §9.3 T8 | 仍存在（≤11.6 ms） |
| **B5** | 1 帧混合压在**辅音起音帧**上（0.5/0.5） | `xf_applied_check.json`（`mixedIsConvexAvg=true`，混合的是 `mel_n[0]`） | 已生效，**影响有限** |
| **B6** | 样本级爆音 | `audio_diagnosis.md` §3.1：相邻样本差 p99.9=0.761，**0 个跳变事件** | **已排除** |
| **B7** | 帧级空洞 | `boundary_diagnostics.json.singleFrameHoles = []` | **已排除** |

---

## 16. 历史报告数据一致性复核（重点：1–4 kHz 占比）

### 16.1 全部出现过"1–4 kHz"数值的位置

| 来源文件 | 测量对象 | 数值 | 归一化口径（由文件推断） | 评价 |
|---|---|---|---|---|
| `stage3\audit_steps40.json` → `spectrum.bands["1000-4000Hz"].energyPct` | `out\面包会有的_steps40_short.wav` | **45.753%** | `totalPower = 2,158,069,263.26`，262144 点 FFT，**含 DC**（`dcPowerPct` 单独给出 0.0369） | 基准 |
| `stage3\audit_steps8.json` | `out\面包会有的_steps8_short.wav` | **53.428%** | 同上（`totalPower=2,007,025,761.31`） | 基准 |
| `stage3\audit_soft.json` | `out\面包会有的_steps40_温和版.wav` | **45.754%** | 同上（`totalPower=90,437,200.70`）→ **与 steps40 几乎相同**，证明温和版是纯增益 | 交叉验证通过 |
| `stage3\deep_steps40.json` → `harmonicSummary.bandMedian["2k-4k"]` | 同上 steps40 | **21.9%** | **"非谐波残差内部的频带分布"的中位数**（不是全能量占比） | **口径不同，不可与 45.753% 比较** |
| `stage3\hypo_out.txt` / `loudness_out.txt` → `relBands["1000-4000"]` | steps40 / 温和版 / 候选 A/B/C | **45.776%** | 另一脚本 `loudness_test.py` 的 `relBands` | 与 45.753% **差 0.023 个百分点** → **同一口径、不同 FFI 实现的小误差** |
| `stage3\step2\before_after_metrics.json` → `files.*.D_spectrum.bandPct["1000-4000"]` | steps40 / steps20 | **56.76% / 56.33% / 53.43%**（含 steps8 引用） | 标注 `nfft = 262144` | ⚠️ **与 45.75% 相差约 11 个百分点** |

### 16.2 🔴 一致性问题的定位【事实 + 推测】

**事实**：`stage2_report.md` §7 引用了 `before_after_metrics.json` 的 56.76% / 56.33%；`audio_diagnosis.md` §2.2 与 `简洁总结.md` 引用的是 45.75% / 45.8% / 56.76%（**同一份 简洁总结 里两套口径混用**：§七 写"1–4 kHz 占 45.75%"，而 `step2_report` §7 写 56.76%。**两者的频谱是同一等级的材料，可以判断这是口径差而非音频差**）。

**关键观察**：`before_after_metrics.json` 的两条记录里，`200-1000` = **38.57% / 39.89%**，而 `audit_steps40.json` 的 `200-1000` = **50.58%**。**两条记录里 200–1000 也差了 12 个百分点，方向与 1–4 kHz 恰好相反** ⇒ **这是同一个"总量除法"的两种分母造成的**，不是两次不同测量。

**【推测（本报告明确标注为推测）】** 最可能的口径差异是：
- `audit_*.json`：`totalPower` 是 **20 Hz 以上 + 含 DC** 的全频段功率（262144 点、Hann/矩形窗未知）；
- `before_after_metrics.json`：`D_spectrum` 的 `bandPct` 可能是**对某个子集（例如只统计到 16 kHz、或只统计非零 bin、或用了频带加权）做分母**。

> **本报告不裁定哪一个是"对"的**。**这条必须在报告中以"无法核实"结尾**——按用户要求，**不为统一数据而重跑高负载分析**。

### 16.3 其他已知的不一致 / 易误读点

| # | 事实 | 影响 | 本报告处理方式 |
|---|---|---|---|
| H1 | `deep_dive.py` 的 `residualByBandPct` 是**逐帧**的"残差内部"分布（如 200–800 = 84.2%），而 `harmonicSummary.bandMedian` 是**全曲非谐波能量的频带中位数**（200–800 = 8.0%）。**两者 10 倍差距不是错误，是口径不同** | 极易被误读为"矛盾" | 明确标注：`audio_diagnosis.md` §2.5 表格用的是 `bandMedian` 口径（正确） |
| H2 | `audio_diagnosis.md` §1 第 7 条："音符 4 有 15 帧 >50 cents、P95 = +1797 cents" vs `f0_validation.json`：steps40 的 `framesOver50c` **= 5** | **两个 P95/帧数来自不同检测器实现**（`deep_dive.py` 自相关 vs `f0_validate.py` 自相关+阈值）。**具体差异原因无法静态核实** | 一律注明"检测器读数，非实际音高" |
| H3 | `stage3\step2\boundary_diagnostics.json` 的 `_note` 自称"由 xf_applied_check.json + before_after_metrics.json 汇总生成" | 是**二次汇总**，不是原始测量 | 引用时注明为派生文件 |
| H4 | `step2_report.md` §3.2 引用 `p01_offline_result.json` 的 `spectrumMaxDeviationDb = 118.11 dB`，同时**自我否定**"这是工具缺陷，不要引用" | 该数值**不可用** | 本报告**不引用**，只引用 `maxAbsResidual = 4.8e-05 ≈ 1.5 LSB` |
| H5 | `p01_offline_result.json` 的 `maxAbsResidualAfterUndoGainAndDc = 4.801e-05`，而 `verify_p01_offline.py` 的注释说"≈1 LSB（3.05e-5）" | **4.801e-05 / 3.05e-05 ≈ 1.57 LSB**，`step2_report` 写"≤1 LSB"**不准确**（应为 ≤1.6 LSB） | 以文件数值为准：**残差 ≤ 1.6 LSB（即 ≤ −116 dBFS 相对满刻度），仍足以支持"纯增益"结论** |
| H6 | `stage3\step2\render_summary.json` 自称"由 render_log.txt 解析重建" | 是重建文件，非原始写出 | 与 `render_log.txt` 逐行核对，**内容一致**（本阶段已核对） |
| H7 | `阶段2报告.md` §9.1 记"RMS −5.24 dBFS / DC −0.0137"，而 `audio_diagnosis.md` 记 −5.40 / −0.0142 | 对应**不同音频文件**（阶段2 报告的对象与 `_short.wav` 不一定同一个） | **无法核实**：阶段2 报告未标明 wav 路径 |
| H8 | `hypo_out.txt.H1b_quantization_alias` 的 `est_nyquist_artifact_db_rel_peak = 2.8` 在 3 个不同峰值下**完全相同** | 该字段像常量/占位，**可信度低** | 不引用 |

---

## 17. 结论分层：已确认 / 尚未验证 / 证据不足

### 17.1 已确认问题（证据足够支撑"存在"这一事实）

| # | 确认项 | 类别 |
|---|---|---|
| C1 | 音频在 Step2 修复后**仍被用户听判为"轰鸣 + 刺耳 + 音色不自然 + 音量跳变"** | 用户试听（最高权） |
| C2 | 引擎**只加载 2 个模型**（acoustic + vocoder），`dsdur/dsvariance/dspitch` 从未被打开 | 源码事实 |
| C3 | `f0` 在每个音符内是**常数方波**，交界处 1 帧阶跃 | 源码事实 |
| C4 | `breathiness` 恒 0、`velocity` 恒 1、`gender` 恒 0、`voicing` 只有 3 个取值 | 源码事实 |
| C5 | 辅音时长对所有音素固定 **58 ms（5 帧）** | 源码事实 |
| C6 | 每个音符的 mel 长度**恒等于 slot（65 帧）**，即模型输出长度被人工钉死 | 源码 + 渲染报告 |
| C7 | Mel/f0/声码器/采样率/hop/mel 参数**全部自洽**，无形状错误 | 交叉核对 |
| C8 | `song.json` 的 `vib/port/fall` 字段**引擎完全不读** | 源码事实 |
| C9 | 20–200 Hz 能量仅 **0.045%**、无 50/60/86 Hz 峰 ⇒ **真低频轰鸣可排除** | 已有 JSON |
| C10 | >8 kHz 仅 **0.916%** ⇒ **嘶声型刺耳可排除** | 已有 JSON |
| C11 | 电平与 DC 已达标（Peak −1.00 dBFS、DC≈0、近削波 0、NaN/Inf 0） | Step2 报告 |
| C12 | 1–4 kHz 占比在**不同工具下有约 11 个百分点的口径差**，历史文件混用了两套口径 | 文件比对 |

### 17.2 尚未验证的关键问题（需要新实验才能判定）

| # | 问题 | 为什么现在不能判定 |
|---|---|---|
| U1 | `durations` 的语义是**帧**还是**音素内部单位**？ | 需读 acoustic/dur ONNX 图；本阶段未打开 |
| U2 | 当前音频里**是否存在等长的 `f0==0` 段**（→ 86 Hz 激励） | `f0_all` **未落盘**；渲染报告只记了长度 |
| U3 | mel 的数值刻度是否落在声码器训练分布内 | 声码器 yaml 未给输入刻度要求 |
| U4 | "轰鸣"在用户听感上对应 R1（基频过强）还是 R3/R4（交界低频冲击）还是别的 | 只能靠对照试听 |
| U5 | "刺耳"是否主要由 S1（breathiness/voicing 错配）造成 | 需要"只改这两条曲线"的单变量对照 |
| U6 | 交界处的"起落"包络是否可闻 | 需要 A/B |
| U7 | 1 帧混合压在辅音起音帧上是否造成起音钝化 | 需要 A/B |

### 17.3 证据不足（本报告**明确无法**下结论）

| # | 项 | 原因 |
|---|---|---|
| E1 | 1–4 kHz 占比的"正确值" | 两套口径无法在不重跑测量的前提下统一 |
| E2 | 实际音高是否错误 | 自相关检测器的倍频误判未被独立验证 |
| E3 | 86 Hz 嗡鸣在**当前**音频中是否存在 | 缺 f0 曲线落盘 |
| E4 | 模型内部是否在应唱区产出静音帧 | 需要 mel/帧级 energy 对照 + 模型内部输出 |
| E5 | `stage2_report` 所述"steps20 异常帧更多"是否稳定 | 单次渲染，无重复 |

---

## 18. 风险分析

| # | 风险 | 触发条件 | 影响 | 缓解（本阶段已做 / 未来建议） |
|---|---|---|---|---|
| **K-1** | **接 `dsdur` 时音素 ID 表用错**（4 份不同的 `*.phonemes.json`） | 直接复用 `0101_..._acoustic.phonemes.json` | 发音全乱，浪费一次渲染 | 必须在接入前**逐项 diff 4 份 ID 表**（零渲染） |
| **K-2** | **接 `dsdur` 时 `durations` 单位再错一次** | 沿袭当前"帧"假设而实际是别的单位 | mel 长度爆炸或塌缩 | 先做**纯 ONNX 图静态检查**（E1），确认输入语义 |
| **K-3** | **hidden_size 256 vs 384 的跨模型拼接** | 试图把 dur/var 的 256 维 encoder 输出直接喂 acoustic | 形状不匹配 / 得到垃圾 mel | 明确：**acoustic 自成一条链**，辅助模型只输出 **曲线**（时长、breathiness、voicing、pitch），不输出 encoder 特征给 acoustic |
| **K-4** | **8 GB 内存不足**：同时加载 acoustic(267 MB 权重) + vocoder(54 MB) 已实测最低可用 **875 MB**（`render_summary.json.mem.perNote`） | 再加载 dur(24+14 MB)+variance(24+22 MB)+pitch(24+60 MB)+linguistic 三份 256 维 encoder | **极可能 OOM** | **一次只加载一个辅助模型**；每接一个先测 `rss`；`enable_mem_pattern=False` 已开 |
| **K-5** | **dsdur 词典解析**：13.4 MB YAML，极简解析器不支持 `symbols:` 段的完整结构 | 接入时仍然手写解析 | 读错词典 | 若需要，接入时可**逐行流式解析**（内存 O(1)），不需要 PyYAML |
| **K-6** | **dsdur\dsconfig.yaml 引用的 `variance: ...dur.qixuan.variance.onnx` 文件不存在** | 按配置去加载 | `FileNotFoundError` | 接入前把该行当作**无效引用**处理，仅用 linguistic + dur |
| **K-7** | **用户"1 帧混合压在辅音起音帧"的副作用** | 一旦加长淡化 | 起音被钝化，可能更"糊" | 已冻结，**不再加长**（用户明令） |
| **K-8** | **重复渲染烧时间**：单次 steps=20/5 音符 = **111.42 s**，steps=40 历史 ≈ 95 s/5 音符 | 盲目多次 A/B | 累计数十分钟 + 内存风险 | 每轮**最多 1 次**渲染；先做完所有零渲染检查 |
| **K-9** | **历史数据误引用**（1–4 kHz 口径） | 直接抄 45.75% 或 56.76% | 结论方向错误 | 本报告 §16 已标注 |
| **K-10** | **旧源码误当当前源码**（`review_package\engines.py` 22116 B） | 按旧行号引用 | 代码审查结论错位 | 本报告统一使用 29772 B 版本 + 明确行号 |
| **K-11** | **预算**：0–30 元，本机无 AVX2 / 无 GPU（`route_check.json`：`AVX2:false, AVX512F:false`） | 任何"上云/换更大模型"的冲动 | 超预算 | 全部实验限定在**本地 CPU + 已装包**内 |

---

## 19. 低资源环境下的未来实验方案（**仅提出，不执行**）

> ### ⚠️ 总则
> - **以下每一项实验都必须先经用户明确批准才能执行。本阶段不开始任何一项。**
> - **一律单变量**：一次只改一个东西；一次只渲染**一次**。
> - 渲染优先 **单次、短音频（≤5 音符 / ≤4 s）、steps=20**，并**严格监控内存**（沿用 `run_stage2_test.py` 的 `availMB < 350 MB` 中止阈值）。
> - **不推荐**：盲目 EQ、压缩、限幅、高通、大幅削 2–4 kHz、**延长交界淡化**、一次性改多个参数、批量渲染、长音频。
> - **先零渲染、后渲染**：E0–E3 全部为"只读/离线"，不需要模型推理。

### 19.1 第一批：**零渲染**（只读文件 / 只跑 `plan()`，不加包、不推理）

| 编号 | 实验 | 方法 | 资源 | 预期产出 | 需批准 |
|---|---|---|---|---|---|
| **E0** | **`plan()` 静态核对**（不 load 模型） | 只 import `engines` 与 `phonemize`，调 `DiffSingerEngine.plan(song)`；**不调用 `_sessions()`**；dump 每个音符的 `tokens / durs_row / mf_exp / voicing 曲线` 到 JSON | 秒级 CPU，内存 < 100 MB | 确认 `durations=[5,60]`、`voicing` 阶梯、`F==65` 的**程序性事实**（本报告是从源码推的，这一步是**可复现的落盘证据**） | 需 |
| **E1** | **ONNX 图静态检查**：读 4 个 `.onnx` 的**输入输出名与维度**（只 `onnx.load` 图结构，或直接读 protobuf 头，**不 create session、不 run**） | 用**已装**的 `onnx 1.23.2`（依赖 numpy/protobuf 均已在，**无需安装**）读取 `acoustic / dsdur.dur / dsdur.linguistic / dsvariance.variance / dspitch.pitch` 的 IO 声明 | 逐个读，**一次一个**，内存 < 500 MB | 回答 §6.2 的 `durations` 语义、U1；确认辅助模型的接口 | 需 |
| **E2** | **音素 ID 表 diff** | 纯文本比对 4 份 `*.phonemes.json`（2339/2306/2339/2300 B） | 秒级 | 回答 K-1 | 需 |
| **E3** | **`f0_all` 逐帧枚举（离线）** | **不渲染**：用源码里的同一套 `start/slot/keep/sil` 逻辑在 Python 里**符号化重算** f0 数组（只依赖 `song.json` 与源码常量），统计"每段连续 `f0==0` 的长度" | 秒级，无模型 | 回答 U2：**当前声码器实际收到的 f0 曲线里有没有等长 0 段**（若有 → R2 复活；若无 → R2 可降级） | 需 |

> **E0–E3 是最便宜的一批**，全部零推理、零渲染、零安装。**强烈建议作为下一项批准的实验。**

### 19.2 第二批：**单次渲染**（每项独立批准，最多 1 次渲染/项）

| 编号 | 实验 | 单变量 | 资源预估 | 判据 |
|---|---|---|---|---|
| **E4** | **"只改 `breathiness`/`voicing` 曲线"**（接管 S1） | 保持其它一切不变，把 `voicing` 从二值阶梯改为**元音段带 20 ms 渐变**，`breathiness` 从 0 改为一个**固定小常数的平滑曲线**（例如 0.15 常数或一条慢变曲线） | steps=20、5 音符 ≈ 110–120 s；内存沿用现有保护 | 若"刺耳"明显下降 → S1 得到支持；否则 S1 降级 |
| **E5** | **"只把 `f0` 从常数改为带 15 ms 起音滑音 + 5.5 Hz ±15 cents 颤音"**（接管 N1） | 其它不变 | 同上 | 若"音色不自然/呆板"改善 → N1 得到支持 |
| **E6** | **"只把辅音时长从 5 帧改为按音素类型分档"**（接管 N3） | `_alloc` 改为查表：爆破音 b/d/g 3 帧、擦音 h/s/x 6 帧、鼻音 m/n 4 帧、半元音 y/w 4 帧；**总长保持 slot** | 同上 | 若"咬字不自然"改善 → N3 得到支持 |
| **E7** | **"只把 `steps` 从 20 提到 40"**（接管 S6） | 仅 steps | ≈ 180–230 s（1.6–2×）；这是**最贵**的一项，**建议排在最后** | 若明显改善 → 问题部分来自采样不足；若不改善 → 排除 S6 |

> **每一轮只做一项**，渲染后**必须**由用户试听判定，AI 只提供客观对照（不得声称"已改善"）。

### 19.3 明确**不建议**做的

| ❌ 不建议 | 理由 |
|---|---|
| 继续延长/加强交界淡化 | 用户已冻结；Step2 证据表明边界谱相关不因此改善 |
| 加 EQ / 高通 / 削 2–4 kHz / 压缩 / 限幅 | 低频与高频均已量化排除；削临场区只会更闷；且会掩盖根因 |
| 一次性同时接 `dsdur` + `dsvariance` + `dspitch` | 违反单变量原则；且 8 GB 内存极可能 OOM（K-4） |
| 换成"整句一次前向 + 补 AP/SP token" | 需要改写 T×F 约束，风险最高、工作量最大，**当前不具备资源** |
| 训练/微调 | 无 AVX2、8 GB 内存、预算 30 元 ⇒ 不可行 |
| 批量渲染 / 长音频 | 违反资源约束 |

### 19.4 预算与资源核算（估算）

| 项 | 单价 | 说明 |
|---|---|---|
| 单次 steps=20、5 音符渲染 | ≈ 110–120 s CPU、内存峰值 ≈ 3.5 GB 占用（最低可用 875 MB） | 实测 `render_summary.json` |
| 单次 steps=40 渲染 | ≈ 180–230 s（按 `out\stage2_log_FINAL40.json` 的耗时比例外推） | 历史日志 |
| 电费 | 约 0.1–0.3 元/次 | 30 W–100 W × 2–4 min |
| **软件/服务** | **0 元** | 全程本地、无安装、无下载 |

> **30 元预算完全够用**：本方案的总成本近似为"电费 + 时间"，**不需要任何付费服务**。

---

## 20. 下一阶段建议（**仅建议，未开始**）

1. **先批准 §19.1 的 E0–E3**（零渲染、零安装、秒级）。它们有可能**直接回答 U1/U2 两个最关键的问题**，并且**不消耗任何渲染额度**。
2. **E1 是本方案里性价比最高的一项**：如果 `dsdur` 的 `dur` 模型输出确实是"帧"，而 acoustic 的 `durations` 也按帧解释，那么当前"把 slot 硬切两段"的做法就**必然**让每个字都唱满整个 slot（无 rest、无呼吸）——**这会是"元音不自然 + 每字一顿"的直接结构解释**。
3. **不要在 E0–E3 有结论之前渲染**。渲染一次 ≈ 2 分钟 + 一次内存压力峰值，且**每轮只允许一次**，浪费掉就没有第二轮。
4. 渲染实验的顺序建议：**E4（breathiness/voicing）→ E5（f0 曲线）→ E6（辅音分档）→ E7（steps=40）**，按"改动最小 / 最可能命中 S1/N1"排序。
5. **继续冻结交界淡化**，**不要**再试图用 EQ/压缩掩盖问题。
6. 每次渲染后，**由用户试听给出主观结论**；AI 只提供客观指标对照表，并且**必须注明"这些指标不构成音质评价"**。

---

## 21. 当前阶段结论

### 21.1 一句话结论

> **当前音频的"轰鸣 / 刺耳 / 不自然"不能用电平、DC、交界硬切来解释（这三项已量化排除或已修复）。静态审查显示，最可能的系统性根因是：`breathiness` 与 `voicing` 两条由 `dsvariance` 本应预测的曲线被"常数 / 二值阶梯"替代，`f0` 是常数方波，而每个音符又被强制钉成恰好等于 slot 的长度、并逐音符独立前向 —— 模型被喂进与训练分布显著不同的条件输入。**

### 21.2 按证据强度排列（**全部为候选，未经验证**）

| 排序 | 候选根因 | 支撑 | 反证条件 |
|---|---|---|---|
| 1 | **`breathiness`/`voicing` 条件输入与训练分布不匹配**（S1） | 源码 L221–L229/L234/L313–L315 + `dsconfig` 声明 use_*_embed=true + `dsvariance.predict_breathiness/voicing:true` | E4 渲染后刺耳无变化 |
| 2 | **每音符 f0 常数方波 + 无颤音/滑音**（N1） | 源码 L310/L332；`vib/port/fall` 未被读取 | E5 渲染后无变化 |
| 3 | **逐音符独立前向 + mel 长度钉死 = slot**（N2/N4/C6） | 源码 L285/L304/L210–L239 + 渲染报告 melFrames==65 | 若 `durations` 语义确认为"帧"且合法，则本条降级 |
| 4 | **基频过强 / 频谱倾斜陡（H1 主导）**（R1） | `harmonicSummary.h2minusH1_dB_median = −3.1 dB` | 与标准人声参照对比后不成立 |
| 5 | **交界 −18 dB / +13 dB 包络起落**（B1/R4） | `boundary_diagnostics.json` | 试听未察觉 |
| 6 | **辅音时长全固定 58 ms**（N3） | 源码 `_alloc` | E6 渲染后无变化 |
| 7 | 声码器输入刻度不匹配（S4） | 纯假设 | — |
| 8 | steps=20 采样噪声（S6） | 异常帧 11→25（单次观测） | E7 无变化 |

### 21.3 本阶段**不能**声称的（再次强调）

- **不能**声称"已定位根因"——表 21.2 的 8 条**全是候选**。
- **不能**声称"修复后会变好"——本阶段**没有做任何修复**。
- **不能**声称"已试听"——**AI 没有听过任何音频**。
- **不能**声称"已验证模型推理结果"——本阶段**没有运行任何推理**。
- **不能**把 §16 中任何 1–4 kHz 数值当作"权威口径"。

---

## 附录 A：本阶段引用到的源码位置索引（当前 29772 B 版本）

| 主题 | 位置 |
|---|---|
| 模型路径常量 | `engines.py` L33–L41 |
| Session 构造（只 2 个模型） | `_make_sessions()` L68–L79 |
| 电平上限常量 | L103–L104 |
| `_write_wav()` | L107–L140 |
| `_f0_from_notes()`（死代码） | L143–L157 |
| `capabilities()`（modelsUnused） | L186–L192 |
| `_alloc()` 辅音硬编码 5 帧 | L200–L207 |
| `note_plan()` | L210–L239 |
| `plan()` | L241–L257 |
| `render()` 开始 / total_frames | L259 / L273 |
| 逐音符循环 | L285–L403 |
| feed 构造（f0/breathiness/voicing/gender/velocity 常数） | L306–L325 |
| 模型调用 `sa.run(["mel"])` | L326 |
| keep / sil / f0=0 | L328–L337 |
| start / slot / end | L340–L349 |
| 交叉淡化分支 | L350–L381 |
| 硬覆盖分支 | L382–L387 |
| 尾部裁剪 ncut | L405–L410 |
| 声码器调用 | L411–L413 |
| 报告字段（timeline/level/crossfade） | L418–L444 |
| 统一入口 `render()` | L526–L550 |

## 附录 B：本阶段引用到的数据文件索引

| 文件 | 用途 |
|---|---|
| `stage3\step3\manifest_current.json` | 本阶段生成的**静态文件清单**（86 个文件 + SHA256，不含备份副本） |
| `stage3\step2\render_once\render_summary.json` | Step2 渲染结果（timeline / level / crossfade / notes / mem） |
| `stage3\step2\render_log.txt` | Step2 渲染逐行日志（本阶段已与 render_summary 核对一致） |
| `stage3\step2\before_after_metrics.json` | A 电平 / B 交界 / C 音高 / D 频谱（两音频） |
| `stage3\step2\boundary_diagnostics.json` | 交界派生汇总（二次汇总文件） |
| `stage3\step2\f0_validation.json` | 音高异常帧逐条（检测器读数） |
| `stage3\step2\xf_applied_check.json` | 淡化是否进入拼接的离线核对 |
| `stage3\step2\p01_offline_result.json` | P0-1 离线等价验证 |
| `stage3\audit_steps40.json` / `audit_steps8.json` / `audit_soft.json` | Step1 音频审计（频谱/谐波/连续性） |
| `stage3\deep_steps40.json` | Step1 深度分析（harmonicSummary / lowband / dcTrack / 逐帧） |
| `stage3\perframe.txt` | 逐帧 323 行 `t/rmsDb/cent/hi4k/hi8k/lo200` |
| `stage3\hypo_out.txt` / `stage3\loudness_out.txt` | 假设检验与纯增益候选（口径 B） |
| `stage3\vocoder_io.json` | 声码器 IO 声明与直接消费者节点 |
| `out\route_check.json` | CPU 特性（**AVX2=false**）、steps 耗时曲线 |
| `audio_diagnosis.md` | Step1 诊断报告 |
| `stage3\step2\step2_report.md` / `简洁总结.md` | Step2 报告与摘要（含用户 7 项试听反馈） |
| `阶段2报告.md` | 阶段 2（含 86 Hz 嗡鸣的实测记录） |
| `报告.md` | 阶段 1（架构、资源、授权） |

---

*本报告未修改任何源码、未渲染任何音频、未运行任何模型推理、未安装或下载任何文件、未修改声线库、未关闭任何应用/进程。全部结论均为静态审查与既有数据的汇总，等待用户审阅后决定是否批准 §19.1 的零渲染实验。*
