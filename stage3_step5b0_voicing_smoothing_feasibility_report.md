# SVS-Agent Stage3 Step5-B0：Voicing 平滑静态可行性研究报告

> 执行者：后台 worker agent（Computer Use 会话）
> 日期：2026-11-28（Asia/Shanghai）
> 性质：**纯只读静态研究**——零改码、零推理、零渲染、零 ONNX 加载、零依赖安装、零下载、零公开资料库改动
> 结论锚点：见 §七，**明确择一 = C（证据不足）**

---

## 一、执行环境与只读边界

| 项 | 值 |
|---|---|
| 项目根 | `C:\Users\730\.dsh\dsh_orb\svs-research` |
| 被分析源码 | `src\engines.py`（**未改动**，只读取 + 原样复制） |
| 声线库 | `E:\svs\qixuan\Qixuan_v2.7.0_DiffSinger_OpenUtau`（只读） |
| Python | `E:\Python313\python.exe`（numpy 已装；**未安装任何新包**） |
| 诊断脚本 | `experiments\stage3_step5b0\diagnostics\diag_voicing_static.py` |
| 脚本内硬保证 | 不 `import onnx` / `import onnxruntime`；不调用 `_sessions()`；只调用 `plan()`（纯音素化 + 帧算术） |
| 脚本自检结果 | `session_created: false`、`onnx_imported: false`（已落盘于 `static_summary.json`） |
| RAM 查询 | `Get-CimInstance Win32_OperatingSystem` **被沙箱拒绝（Access Denied）** —— 本阶段未做内存门槛判定，也**不需要**（无模型加载） |

**关于沙箱**：Python 子进程**可以**正常运行（未受阻），诊断全部实际执行并落盘，不存在"假装跑过"。

---

## 二、问题 1：当前源码与历史报告的一致性

### A 类：已确认事实

| 检查项 | 本次实测 | 历史报告值 | 一致 |
|---|---|---|---|
| SHA256 | `072839F2DB4F6EE7002337E058A3D42F255B5D550F6276B2CF4CB79DBE5F8F84` | `072839f2…5f8f84` | **是** |
| 字节数 | **29,772 B** | 29,772 B | **是** |
| 行数 | **554 行**（`Get-Content` 计数） | 554 行 | **是** |
| 行尾 | **CRLF 554 个，裸 LF 0 个** | CRLF | **是** |
| 修改时间 | 2026/11/28 0:32:01 | — | 未被本次任务触碰 |

> 注：按 `\r\n` 切分得 555 段，是因为**文件以 CRLF 结尾**（末尾空段），不是行数不符。

### 与历史报告**不一致**的地方（必须指出）

| 历史报告声称 | 实测 | 性质 |
|---|---|---|
| Step3 报告 `stage3_step3_diagnostic_report.md` 为 **602 行** | 实测 **785 行** / 72,476 B / SHA256 `CC9E2D49…332A2AF` | **用户提供的行数有误**；内容本身可核对 |
| 报告里的 A2 行号引用（L221–L229 / L319–L325） | 与源码**逐字一致** | 行号引用**正确** |
| §6.3 A2 描述为"**只有两种取值**：清辅音 0.0（或鼻音 0.55）、元音/其它 1.0" | 实际是**三种取值** {0.0, 0.55, 1.0}；Step3 自己在 §S1（L492）与 §N5（L513）写对了"0/0.55/1.0" | **Step3 报告内部措辞不统一**（A2 用"两种取值"却同时列出 0.55） |

**结论（问题 1）**：源码**与历史报告完全一致**（SHA / 字节 / 行数 / 行尾 / 代码内容）；但**用户与 Step3 报告给出的"602 行"不成立**，实际 785 行。

---

## 三、问题 2：三档 0 / 0.55 / 1.0 的实际来源（精确文件:行号）

### A 类：已确认事实

**取值来源（唯一的取值点）** —— `src\engines.py` **`note_plan()` L220–L229**：

```
L220  voice = []
L221  for p in phon:
L222      tail = p.split("/")[-1]          # 只取音素名最后一个 / 之后的部分
L223      if tail in ("m", "n", "ng"):
L224          voice.append(0.55)           # <-- 0.55 唯一出处
L225      elif tail in ("b","c","ch","d","f","g","h","j","k","l","p","q",
L226                    "r","s","sh","t","x","z","zh"):
L227          voice.append(0.0)            # <-- 0.0 唯一出处
L228      else:
L229          voice.append(1.0)            # <-- 1.0 唯一出处（兜底 else）
```

**铺到帧上（唯一的铺开点）** —— `src\engines.py` **`render()` L312 + L319–L325**：

```
L312  "voicing": np.zeros((1, mf_exp), np.float32),   # 先全 0，dtype float32
L319  a = 0
L320  for ti_, d_ in enumerate(durs_row):
L321      b = min(mf_exp, a + d_)
L322      feed["voicing"][0, a:b] = npn["voicing"][ti_]   # 整段赋值 = 阶梯，无插值
L323      a = b
L324  if a < mf_exp:
L325      feed["voicing"][0, a:] = npn["voicing"][-1]
```

**关键结构性事实（全部 A 类）**：

1. **`1.0` 是 `else` 兜底**，不是"元音判定"。凡是尾部字母**不在**上面两张表里的音素（含所有 `zh/a`、`zh/ai`、`zh/an`… 以及 `zh/w`、`zh/y`、`zh/y0`）一律拿 `1.0`。
2. **`0.55` 分支在本曲只被命中 1 次**（`zh/m`，音符 0「面」）。
3. **没有任何插值**：L322 是**整段切片赋值**，段内恒定，段边界是**单帧阶跃**。
4. **数值不来自模型、不来自配置、不做归一化**：全文件 grep `voicing` 共 13 处命中，其中**只有 L221–L229 一处产生数值**；L312/L319–L325 只负责搬运。
5. `float32` 存储使 `0.55` 实际为 **0.550000011920929**（`np.float32(0.55)`），不是精确 0.55。

---

## 四、问题 3–5：voicing 语义 / `use_voicing_embed` / 是否接受连续输入

### 4.1 问题 3：voicing 的真实语义

**A 类（可从本地证据确认）**：
- 它是 acoustic 模型的一个**逐帧条件输入通道**（`feed` 键名 `voicing`，L312），与 `f0` / `breathiness` / `gender` / `velocity` 同级同形。
- 本地声线库**明确把它当作一条"应由模型预测的曲线"**：`dsvariance\dsconfig.yaml` 有
  `predict_voicing: true`；且存在独立的 `0102_qixuan_muon1_multivar.qixuan.variance.onnx`（**23,504,232 B**），其用途就是输出逐帧 `breathiness` / `voicing`。
- 因此"voicing 是一种**逐帧标量发声/浊音强度曲线**（连续值域）"这一点，有**本地配置证据**。

**B 类：高可信推测**：
- 值域在训练数据里是**连续量**（因为由回归头预测），而不是 3 个离散档位。

**D 类：未验证**：
- voicing 的**精确值域与归一化方式**（是否恒在 [0,1]？是否有 per-utterance 标准化？）**未验证** —— 只能靠读 variance ONNX 图或官方实现确认。
- 它是"发声**概率**"还是"浊音**强度**"还是"非周期成分比例"——**未验证**。

### 4.2 问题 4：`use_voicing_embed` 的真实作用

**A 类**：`dsconfig.yaml` L14 `use_voicing_embed: true`（只读实测，SHA256 `94DBA50D…951127`，708 B）。

**D 类：未验证 —— 关键边界**：
- **本地无 DiffSinger 源码、无官方文档**（已检索 `E:\svs` 全树，只有声线库 yaml/json/onnx，无 `.py` 实现、无 README/官方说明）。
- 按本阶段 §3.1 的边界要求：**"`use_*_embed` = 把该逐帧条件经一层线性/卷积投影后加进条件向量"是 B 类推测**，且该推测**本身不区分输入是连续还是离散**。
- 因此**不得**据此断言：输入必须连续 / 三档一定错 / 训练分布一定期待平滑曲线。三条全部**未验证**。
- 若要坐实，需要**读 ONNX 图**（找 `voicing` 输入后的第一个 `MatMul`/`Conv` 节点）—— 这需要**明确的只读 ONNX 授权**（Step4 的 E1 曾因内存 <1.5 GB 被跳过）。

### 4.3 问题 5：模型是否接受连续 voicing 输入

**B 类：高可信推测**：
- 接口层**不拒绝**连续值：`feed["voicing"]` 是 `float32` 张量 `[1, mf_exp]`，代码可写任意浮点（L322 直接赋值，无量化/取整）。
- 权重层是否**被训练成能吃连续值**：由 `dsvariance predict_voicing: true` 的存在**间接支持**。

**D 类：未验证**：
- 模型**内部如何处理**该通道（线性投影？查表？是否被 squash？）—— 未验证，需读图。

---

## 五、问题 6：当前三档值是否存在**明确问题**

> 严格区分「**明确问题**（A 类，本地证据可直接判定）」与「**可能问题**（推测/未验证）」。

### 5.1 A 类：明确问题（有直接证据，不需要推理即可判定为"错配/可疑"）

| # | 明确问题 | 证据 |
|---|---|---|
| **M1** | **规则与声线库自己的音素分类直接矛盾**：声线库把 `zh/w`、`zh/y`、`zh/y0` 标为 **`type: fricative`**，而项目规则因尾部字母不在表里把它们判成 **`1.0`（完全浊音）** | 声线库 `dsvariance\dsdict.yaml` 的 `symbol/type` 对；源码 L225–L229 |
| **M2** | **本曲实际被 M1 命中**：音符 3「有」的音素是 `['zh/y','zh/iu']`，因此该音符 **65 帧全部 voicing = 1.0、零阶跃**（实测 `changes: []`） | `voicing_curves_static.json` → `notes[3]`、`per_note_summary[3]` |
| **M3** | **`0.55`（鼻音档）在声线库分类体系里没有对应类别**：本地 dsdict 的 `type` 只有 `vowel` / `fricative` / `liquid` 三种，**没有 nasal/sonorant**；且 `zh/m`、`zh/n` 都被标成 `fricative` | `dsdict.yaml` `distinct_values`；`zh_m_n_ng_are_typed` |
| **M4** | **`zh/ng` 根本不存在**：声线库音素表（`0101_…acoustic.phonemes.json` 与 `dsvariance\dsdict.yaml`）**都没有 `zh/ng`**（只有 `en/ng`）。L223 的 `"ng"` 分支对中文**永不命中** | 音素表逐项检索：`ABSENT zh/ng`、`FOUND en/ng` |
| **M5** | **三档是"按字母查表"而非"按音素类别查表"**：`tail = p.split('/')[-1]` 只看末尾字母。任何以 `n`/`m` 结尾、但语义不是鼻音的音素都会被误判（本曲未命中，但规则本身脆弱） | L222–L224 |
| **M6** | **无插值、无过渡**：每次跨 token 的 voicing 变化都是**单帧阶跃，幅度 1.0**（实测 `max_abs_interframe_delta = 1.0`，过渡宽度 = **1 帧 = 11.61 ms**） | L322；`voicing_curves_static.json` → `transition_width_ms` |
| **M7** | **f0 与 voicing 语义不一致**：voicing = 0.0 的 15 帧上，f0 **仍然等于该音高 hz（非 0）** | L310 与 L322；`f0_vs_voicing_static.json` |

### 5.2 B 类：可能问题（推测，不可当结论）

- **P1**：三档值是否落在训练分布之外 —— **推测**，需要 variance 模型的真实输出分布作对照（当前从未运行 variance 模型）。
- **P2**：`0.55` 的经验值是否有依据 —— **无据可查**，声线库与源码均无注释说明其来历（源码 L318 注释只写"辅音低、元音高"）。
- **P3**：单帧阶跃在扩散模型里是否真的表现为可听瞬态 —— **推测**，需渲染 + 客观测量。

### 5.3 关于 f0 与 voicing 语义不一致（§3.2 要求单列）

**A 类事实**：
- `f0` 在整个音符上是**常数**（L310 `np.full((1, mf_exp), hz)`），辅音段同样给 hz，**不给 0**。
- `f0_seg`（L332–L337）只在 `sil = keep - keep_full > 0` 时置 0；本次 `keep == keep_full`（65 == 65）→ **`sil = 0`，该分支永不触发**（实测 `frames_with_f0_zero_in_plan = 0`）。
- 实测：**全部 15 个 voicing=0.0 帧，其 f0 均为非零 hz**。

**B 类推测**：这构成一个**自相矛盾的条件组合**——"告知模型此帧不发声，同时又给一个完整音高的激励频率"。DiffSinger 上游通常用 `f0=0` 或 `f0` 无效来表示 rest/unvoiced。**但**：`f0=0` 是否就是正确改法——**未验证**（可能引发模型对 0 Hz 的除零/对数值异常）。

**重要边界**：f0 本身**不属于本阶段改动范围**（禁止改 F0），此处只作**记录**，作为疑点提交。

---

## 六、问题 7–9：可行性判定 / 候选方案 / 与刺耳的关系

### 6.1 问题 7：是否适合平滑 —— **必须三选一**

**判定：C —— 证据不足**

**判定依据（逐条）**：

| 支撑"适合（A）"的证据 | 强度 | 说明 |
|---|---|---|
| voicing 是连续回归量的通道（variance 模型 `predict_voicing:true`） | 中 | 支持"值域是连续"，**不**支持"必须平滑" |
| 代码侧可无损改成浮点曲线（dtype/shape 不变） | 强 | 只说明**实现可行**，不代表**必要** |
| M1–M6 是明确的规则缺陷 | 强 | 支持"当前三档值得改"，但**改法**未必是"平滑" |

| 阻止直接判"适合（A）"的缺口 | 性质 |
|---|---|
| **G1** `use_voicing_embed` 的真实语义未确认（无本地源码/文档；未读 ONNX 图） | 未验证 |
| **G2** voicing 的值域/归一化方式未知（是否 [0,1]、是否标准化） | 未验证 |
| **G3** 训练分布的真实平滑尺度未知（多宽的过渡才"像训练数据"） | 未验证 |
| **G4** 无任何"刺耳 → voicing"的因果证据（本阶段零渲染） | 未验证 |
| **G5** M1/M2/M4 表明**主要缺陷是"分类规则错"，不是"不够平滑"** —— 平滑一个错误的分类只会得到一条错误的平滑曲线 | A 类 |

**为什么不是 A**：M1/M2 说明"有标签是错的（`zh/y` 被判成完全浊音）"，这类错误**平滑修不好**，只会把错误扩散到相邻帧。把"平滑"当作首要手段，会掩盖真正的规则缺陷。

**为什么不是 B（不适合）**：没有证据表明"平滑一定有害"——`use_voicing_embed` 通道接受 float32，且 variance 模型的存在暗示连续曲线是预期形态。直接否掉同样越界。

→ **C 是唯一不越界的结论。**

### 6.2 问题 8：若未来适合，候选方案及（当前各自缺什么证据）

| 方案 | 内容 | 解决 M# | 缺什么证据 |
|---|---|---|---|
| **C1 分类修正（优先于平滑）** | 把 L222–L229 的"尾部字母查表"改成按**音素完整名**查表，并补 `zh/w`、`zh/y`、`zh/y0`、`zh/l`、`zh/r` 等半浊/近音档 | M1, M2, M5 | 需要**半浊档的合理取值**（0.55？0.3？）—— 未验证 |
| **C2 边界斜坡** | 在 token 交界处做 N 帧线性/升余弦过渡（如 5–10 ms ≈ 1 帧 → 建议 ≥ 3 帧 ≈ 35 ms） | M6 | 需要训练分布的真实过渡宽度（G3） |
| **C3 接入 dsvariance** | 直接用 `dsvariance` 模型输出真实 voicing 曲线 | M1–M6 全部 | 需要 `hidden_size` 256/384 链路决策 + 一次推理（本阶段禁止） |
| **C4 f0 与 voicing 对齐** | 让 voicing=0 帧的 f0 走无效值 | M7 | 需验证 f0=0 是否引发模型数值异常（**高风险**，不建议先做） |

**推荐次序（仅建议，需批准）**：**C1 → C2**；C3 属架构级改动；C4 风险最高且触碰 f0（当前被冻结）。

### 6.3 问题 9：与"刺耳"问题的关系

**A 类**：本阶段**零渲染、零试听**，因此**没有任何**"刺耳 ← voicing"的直接证据。

**B 类：高可信推测**：
- voicing 是**低频/慢变**的逐帧条件；单帧阶跃（11.6 ms）在这种条件下更可能造成**边界处音色突变**，而非高频"刺耳"。
- 相比之下，Step3 §10.1 的 **±15 dB 逐字起落包络**与 Step5-A-R 的 **f0 常数方波**在机制上更贴近"刺耳"。

**C 类：低可信推测**：`zh/y` 被给成 1.0（M1/M2）会让「有」的声母段被当作完全浊音，可能产生**该字起音异常**——但这是**单点**影响，不足以解释全曲刺耳。

**结论**：voicing 与刺耳的关系**仍是未验证假设**；**不应**把 voicing 平滑当作解决刺耳的首选手段。

---

## 七、问题 10：仍未解决的疑点（D 类清单）

| # | 疑点 | 需要什么才能解决 | 需要授权 |
|---|---|---|---|
| U1 | `use_voicing_embed` 的确切结构（投影层形状、是否 squash） | **只读** acoustic ONNX 图，定位 `voicing` 之后的第一个节点 | 只读 ONNX 授权 + 内存门槛 |
| U2 | voicing 的值域与归一化 | variance ONNX 图输出层 + 输出名 | 同上 |
| U3 | 训练时 voicing 曲线的典型过渡宽度 | 上游实现或真实方差模型输出统计 | 推理授权 |
| U4 | `0.55` 这个常数的来历 | 无本地线索（源码/文档均无注释） | 不可解，除非拿到作者说明 |
| U5 | 模型对**未使用**的 `zh/ng` 分支、以及 `zh/w`/`zh/y` 判定的敏感度 | 单变量渲染对比 | 渲染授权 |
| U6 | f0 在 voicing=0 帧保持 hz 是否被模型内部修正 | 读图或渲染对比 | 只读 ONNX / 渲染授权 |
| U7 | `dsvariance` 的 256 vs acoustic 的 384 维链路如何对接 | 架构决策文档 | 架构评审 |
| U8 | `predict_voicing` 的输出是否已 per-utterance 归一化 | 读 variance ONNX 图 | 只读 ONNX 授权 |

---

## 八、问题 11–13：本阶段行为声明

| 问题 | 是否 | 说明 |
|---|---|---|
| **11. 是否改源码** | **否** | `src\engines.py` 未写入；SHA 前后均为 `072839F2…5f8f84`（只读复制到 `source_snapshot\`） |
| **12. 是否推理** | **否** | 未创建任何 `InferenceSession`，未调用 `sa.run()`；脚本自检 `session_created: false`、`onnx_imported: false` |
| **13. 是否渲染** | **否** | 未调用 `render()`，未生成任何 WAV（ZIP 内无音频文件） |

**附加声明**：
- 未改 `E:\svs`（只 stat 与 read）
- 未安装/下载任何东西
- 未关闭任何进程
- 未碰 `C:\Users\730\.dsh\dsh_orb\upload_flat` 与 GitHub
- 未进入 Step5-B 实验

---

## 九、问题 14–15：ZIP 路径与完整性

**问题 14 —— ZIP 路径**：

```
experiments\stage3_step5b0\archives\SVS-Agent-Stage3-Step5B0-Voicing-Feasibility-Package.zip
```

绝对路径：`C:\Users\730\.dsh\dsh_orb\svs-research\experiments\stage3_step5b0\archives\SVS-Agent-Stage3-Step5B0-Voicing-Feasibility-Package.zip`

| 项 | 值 |
|---|---|
| 大小 | **37,309 B** |
| 生成命令 | `tar -a -c -f <zip> README.md manifest.json reports source_snapshot diagnostics`（exit 0） |
| 条目 | 11 个文件（含 `manifest.json`） |
| 不含 | 模型权重 / 声线库 / 音频（wav/mp3/flac）/ onnx / npy —— **已逐条验证无命中** |

**问题 15 —— ZIP 完整性：7/7 全通过**（详见 §十一）

---

## 十、诊断数据索引

| 文件 | 内容 |
|---|---|
| `diagnostics\diag_voicing_static.py` | 诊断脚本（只读、零模型） |
| `diagnostics\static_summary.json` | 总摘要（含 `session_created` / `onnx_imported` 自检） |
| `diagnostics\voicing\voicing_curves_static.json` | 5 个音符的逐帧 voicing 曲线、阶跃位置、取值统计 |
| `diagnostics\voicing\source_provenance.json` | 源码 SHA/字节/行数/CRLF 溯源 |
| `diagnostics\model_config\model_config_static.json` | dsconfig 全量 kv、dsvariance 配置、音素 type 对照 |
| `diagnostics\f0_relation\f0_vs_voicing_static.json` | f0 与 voicing 的逐帧关系 |
| `diagnostics\breathiness_relation\breathiness_vs_voicing_static.json` | breathiness 与 voicing 独立性核查 |
| `source_snapshot\engines.py` | 源码只读快照（与原文件逐字节相同） |

---

## 十一、ZIP 完整性检查（7 项，实测全通过）

| # | 检查项 | 结果 | 实测值 |
|---|---|---|---|
| **C1** | ZIP 可打开且 CRC 全对（`testzip()`） | **PASS** | 无损坏条目；文件条目 11 个 |
| **C2** | 每个文件 SHA256 与 `manifest.json` 一致 | **PASS** | 10/10 匹配，0 不匹配 |
| **C3** | manifest 文件集与 ZIP 实际文件集完全相等 | **PASS** | manifest 10 = ZIP 10（排除 manifest 自身） |
| **C4** | `manifest.json` 自身在包内，且 `file_count` 字段自洽 | **PASS** | `file_count: 10` = 实际 10 |
| **C5** | 不含模型权重/声线库/音频 | **PASS** | `.onnx/.wav/.mp3/.flac/.npy/.pth/.ckpt` 命中 **0** |
| **C6** | 包内 `source_snapshot/engines.py` 与原文逐字节相同 | **PASS** | 29,772 B，SHA `072839F2…5f8f84` |
| **C7** | 打包后 `src\engines.py` **未被改动** | **PASS** | 29,772 B，SHA 仍为 `072839F2…5f8f84` |

**包内 11 个文件清单**：

| 路径 | 字节 |
|---|---|
| `README.md` | 2,890 |
| `manifest.json` | 2,342 |
| `reports/stage3_step5b0_voicing_smoothing_feasibility_report.md` | 24,258（本文件，SHA `66F641BF…0f64c9a6c` 的最终值以包内 `manifest.json` 为准） |
| `source_snapshot/engines.py` | 29,772 |
| `diagnostics/diag_voicing_static.py` | 16,139 |
| `diagnostics/static_summary.json` | 970 |
| `diagnostics/voicing/voicing_curves_static.json` | 23,452 |
| `diagnostics/voicing/source_provenance.json` | 658 |
| `diagnostics/model_config/model_config_static.json` | 5,160 |
| `diagnostics/f0_relation/f0_vs_voicing_static.json` | 2,666 |
| `diagnostics/breathiness_relation/breathiness_vs_voicing_static.json` | 2,088 |

---

## 十二、结论

1. **问题 1**：源码与历史报告**完全一致**（SHA/字节/行数/CRLF 全部吻合）；但 Step3 报告**实际 785 行而非 602 行**，且其 §6.3 A2 的"两种取值"措辞与自身 S1/N5 矛盾。
2. **问题 2**：三档来源锁定 `engines.py L220–L229`（取值）+ `L312/L319–L325`（铺开），`1.0` 是 `else` 兜底。
3. **问题 3/4/5**：voicing 为逐帧连续条件通道（A 类，有 variance 模型佐证）；`use_voicing_embed` 语义、值域、归一化**全部未验证**（本地无 DiffSinger 源码/文档，未读 ONNX 图）。
4. **问题 6**：存在 **7 项明确问题（M1–M7）**，其中 M2 在本曲真实命中（「有」整音符 65 帧 voicing=1.0）、M4 表明 `zh/ng` 分支对中文永不生效。
5. **问题 7**：**选 C —— 证据不足**。
6. **问题 8**：候选方案 C1（分类修正）→ C2（边界斜坡）优先；C3（接 variance）/C4（f0 对齐）需更高授权。
7. **问题 9**：voicing 与刺耳**无直接证据**；机制上更可能造成边界音色突变而非高频刺耳。
8. **问题 10**：8 项未验证疑点（U1–U8），其中 U1/U2/U8 需要**只读 ONNX 授权**。

### 最终三选一

> ## **建议补充证据后再决定**

**理由**：M1/M2 证明"当前分类规则确有错"，但**"平滑"并不是修正这些错误的手段**；而真正决定"该不该平滑、平滑多宽"的三个前提（U1 `use_voicing_embed` 结构、U2 值域、U3 训练分布过渡宽度）**全部未验证**。在 G1–G3 未闭合前进入 Step5-B 单变量实验，得到的将是**无法归因的随机结果**（平滑对了也说明不了，错了也排除不了）。因此**冻结 voicing 方向（B）同样过早**——M1/M2 是真实缺陷，不该冻结。

**建议的最小补证路径（无需推理，仅需只读 ONNX 授权）**：
1. 只读 `0101_qixuan_muon1_acoustic.qixuan.onnx` 图，定位 `voicing` 输入后的首个投影节点 → 关闭 U1；
2. 只读 `0102_qixuan_muon1_multivar.qixuan.variance.onnx` 图，看输出层与是否有归一化 → 关闭 U2/U8；
3. 上述完成后再决定 C1/C2 的**取值与宽度**，届时才具备进入 Step5-B 的条件。

**明确不推荐**：在 U1–U3 未闭合时直接渲染"平滑版 voicing"——那会把两个未验证的假设（该不该平滑、平滑多宽）压进同一个实验结果。

---

## 附：A / B / C / D 分层汇总

**A 类（已确认事实）**
1. 源码 29,772 B / 554 行 / 全 CRLF / SHA `072839F2…`，与历史报告一致。
2. voicing 三档仅在 `engines.py L220–L229` 产生；`1.0` 为 `else` 兜底。
3. 铺开为整段切片赋值（L322），**无插值**；帧间最大跳变 **1.0**，过渡宽度 **1 帧 = 11.61 ms**。
4. 全曲取值 {0.0, 0.55, 1.0}，帧数分布 **15 / 5 / 305**（总 325 帧）。
5. 音符 3「有」（`zh/y`,`zh/iu`）**无任何 voicing 阶跃**，65 帧恒 1.0。
6. `zh/ng` 在声线库**不存在**（仅 `en/ng`）→ L223 的 `"ng"` 分支对中文永不命中。
7. 声线库只有 `vowel/fricative/liquid` 三类，**无 nasal**；`zh/m`、`zh/n` 被标 `fricative`。
8. 声线库把 `zh/w`、`zh/y`、`zh/y0` 标为 `fricative`，项目规则给 **1.0** → **3 处分类错配**。
9. 15 个 voicing=0 帧的 f0 **全部为非零 hz**；`sil` 恒为 0，L334–L337 分支永不触发。
10. `breathiness` 全曲恒 0.0；与 voicing **无任何交叉写入/共享缓冲**（L233/L312 vs L234/L311 完全独立）。
11. 本次诊断 `session_created: false`、`onnx_imported: false`（脚本自检落盘）。

**B 类（高可信推测）**
1. voicing 在训练分布中是**连续缓慢变化**的曲线（由 variance 回归头预测）。
2. 单帧阶跃更可能造成**边界音色突变**，而非高频刺耳。
3. `use_voicing_embed` 语义 ≈ 线性/卷积投影后相加（**不区分连续/离散**）。

**C 类（低可信推测）**
1. `zh/y` 被判 1.0 会令「有」的起音异常（单点影响）。

**D 类（未验证）**
1. U1–U8（见 §七），其中 U1/U2/U8 需**只读 ONNX 授权**；U3/U5/U6 需**渲染授权**。
