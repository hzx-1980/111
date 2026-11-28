# Stage3 Step5-A 单变量轻微颤音实验报告

> 实验日期：2026-11-28　｜　实验目录：`experiments/stage3_step5a/`
> **AI 没有听过任何音频**。本报告只含客观数据与源码事实，听感结论空缺，待用户填写。

---

## 0. 一句话结论

**代码修改正确、静态验证全部通过，但唯一一次有效渲染因 CPU 被其他程序抢占而超时（跑到第 4/5 音符，356.89 s > 内部上限 290 s），未产出 WAV。因此本实验没有可供试听的音频。**

---

## 1. 实验概况

| 项 | 值 |
|---|---|
| 实验名称 | Stage3 Step5-A：单变量轻微颤音 |
| 日期 | 2026-11-28 |
| 测试片段 | `src/song.json`（面包会有的，5 音符，MIDI 67/64/62/60/62，BPM 80，C 大调） |
| 目标长度 | 3.75 s（65 帧 × 5） |
| steps | 20（未增加） |
| 渲染次数 | 2 次尝试，**均无音频产出**（详见 §5） |
| 实验目录 | `C:\Users\730\.dsh\dsh_orb\svs-research\experiments\stage3_step5a` |

---

## 2. 实验参数

| 参数 | 值 |
|---|---|
| 颤音频率 r | **5.5 Hz** |
| 颤音幅度 A | **±15 cents** |
| 波形 | 正弦 |
| 公式 | `f0_new(t) = f0(t) × 2 ** (A × env(t) × sin(2πrt) / 1200)` |
| 应用范围 | 仅 `voicing > 0.9` 的帧（元音段）；清辅音/鼻音段不施加 |
| 起音保护 | 每个连续有声段起始 10 帧（0.12 s × 86.13 fps）升余弦渐入 |
| 尾音保护 | 每个连续有声段末尾 10 帧升余弦渐出 |
| 中心音高 | 不受影响（env 对称、正弦零均值，实测中心偏移 0.0053 cents） |
| 开关 | `vib_on = False` 时输出与输入逐元素完全相同（已验证） |

---

## 3. 修改记录

**修改文件**：`src/engines.py`（**当前已还原为原始版本**）

| 项 | 值 |
|---|---|
| 原始 SHA256 | `072839f2db4f6ee7002337e058a3d42f255b5d550f6276b2cf4cb79dbe5f8f84`（29,772 B / 554 行） |
| 备份路径 | `experiments/stage3_step5a/backup/engines.py`（SHA 与原始一致） |
| 修改后 SHA256 | `91041ceeb6415701c084babc6b05615cb1b3ba0bc6d81ee480f6846f8b448067`（31,856 B / 608 行） |
| 修改后路径 | `experiments/stage3_step5a/modified_source/engines.py` |
| 行尾 | CRLF（与原始一致） |

**改动 4 处，其余一行未动**：

1. `DiffSingerEngine` 类级参数：`vib_on=True`、`vib_hz=5.5`、`vib_cents=15.0`、`vib_ramp_sec=0.12`
2. 新增实例方法 `DiffSingerEngine._apply_vibrato(self, f0, voicing, start_frame, fps)`
3. `render()` 在 `voicing` 铺开后（原 L325 之后）计算 `f0_vib` 并写回 `feed["f0"][0]`
4. `f0_seg = np.full(keep, hz, np.float32)` → `f0_seg = f0_vib[:keep].astype(np.float32)`（保证声码器输入与模型输入同源）

### 3.1 补丁版本修复记录（重要，如实记载）

**v1 补丁有 bug**：`_apply_vibrato` 被插入在 `@staticmethod` 与 `_alloc` 之间，导致装饰器挂到了新方法上，`_alloc` 变成实例方法。

- 症状：`TypeError: DiffSingerEngine._alloc() takes 2 positional arguments but 3 were given`
- 后果：第一次渲染尝试在**第 1 个音符**即崩溃（退出码 5，无 WAV）
- 检测方式：由后台 agent 的 `line_merge_diagnosis.json` 发现（hunk 分析显示 `alloc_decorated_staticmethod_in_modified: False`）
- **修复**：v2 改为插入到 `_sessions()` 之后、`_alloc` 注释之前，并加 AST 断言强制校验装饰器归属

---

## 4. 静态验证（17 项 + 2 项附加）

脚本：`validation/static_validate.py`　结果：`validation/static_validation.json`

| # | 检查项 | 结果 |
|---|---|---|
| 01 | 修改范围是否仅涉及颤音 | ✅ 4 个 hunk，均为插入或 f0 行替换 |
| 02 | 原始 F0 基准是否不变 | ✅ 输入数组未被就地修改 |
| 03 | 颤音仅用于有声区 | ✅ `voicing<=0.9` 帧 cents 严格为 0 |
| 04 | 频率 5.5 Hz | ✅ FFT 峰值命中（容差 ±0.5 Hz） |
| 05 | 幅度 ±15 cents | ✅ 稳态最大 \|cents\| = **14.9947** |
| 06 | NaN | ✅ 0 |
| 07 | Inf | ✅ 0 |
| 08 | 非正 F0 | ✅ 0 帧；最小 F0 = **388.62 Hz**（基准 392） |
| 09 | 影响音符时长 | ✅ 未改动 durations/consFrames/vowelFrames |
| 10 | 影响音符顺序 | ✅ 无 |
| 11 | 影响歌词 | ✅ 无 |
| 12 | 影响音素 | ✅ 无 |
| 13 | 影响 Mel 长度 | ✅ `mf_exp`/`keep` 逻辑未变，`f0_seg` 仍为 `keep` 长 |
| 14 | 改变其他生成参数 | ✅ breathiness/voicing/velocity/gender/depth/steps 构造原样 |
| 15 | 改变声线或模型 | ✅ ACOUSTIC/VB_ROOT/VOCODER 常量未变 |
| 16 | 引入新依赖 | ✅ import 集合完全相同 |
| 17 | 影响静音区 | ✅ `f0_seg[keep - sil:] = 0.0` 仍在赋值之后（行 386→390） |
| 18 | `vib_on=False` 等价性 | ✅ `numpy.array_equal = True`，最大差 0.0 |
| A1 | 从 modified_source 真实 AST 抽取 | ✅ 抽取第 204–243 行，1571 字节 |
| A2 | 公式一致性 | ✅ 与 `f0*2**(A*env*sin/1200)` 最大偏差 **5.68e-14 Hz**；稳态 env≈1（偏差 0.000525） |

**综合判定：`static_validation_result = PASS`，failed_items = []**

> 说明：v1 补丁下该脚本同样 PASS（因为它只测 `_apply_vibrato` 的数值行为，测不出装饰器归属错误）。这是"静态验证通过 ≠ 能跑"的一个真实教训，v2 已补 AST 断言。

---

## 5. 渲染结果

**结论：未成功，无 WAV 产出。**

### 5.1 尝试 1（v1 补丁）

| 项 | 值 |
|---|---|
| steps | 20 |
| 结果 | ❌ 第 1 个音符崩溃 |
| 退出码 | 5 |
| 耗时 | 约 30 s（加载 9.16 s + 快速失败） |
| 错误 | `TypeError: DiffSingerEngine._alloc() takes 2 positional arguments but 3 were given` |
| WAV | 无 |
| 重试 | 未重试 |
| 源码 | 已从备份还原 |

### 5.2 尝试 2（v2 补丁，静态验证通过后）

| 项 | 值 |
|---|---|
| steps | 20 |
| 开始时间 | 2026-11-28 13:12:48 |
| 模型加载 | 33.16 s |
| **单音符耗时** | 83.94 / 83.56 / 86.17 / 91.32 s |
| 完成音符 | **4 / 5** |
| 累计渲染耗时 | **356.89 s** |
| 停止原因 | 超时保护：350 s > `max_seconds=290s` |
| 退出码 | 4 |
| WAV | **无**（`renders/` 为空） |
| 重试 | **未重试**（本阶段上限 1 次，已用完） |
| 源码还原 | ✅ SHA 恢复为 `072839f2db4f6ee7…`，与原始逐字节一致 |

### 5.3 内存与负载

| 时间点 | 可用内存 | CPU 负载 |
|---|---|---|
| 开始 | 1152 MB | 85% |
| 加载后 | 922 MB | 88% |
| 第 4 音符 | 840 MB | 89% |

内存全程未低于 814 MB，**未触发内存保护**；失败原因是**超时**，不是 OOM。

### 5.4 为什么比 Step2 慢 4 倍

| 对比 | 单音符耗时 |
|---|---|
| Step2（2026-11-27，steps=20，5 音符总计 111.42 s） | **约 22 s/音符** |
| **本次**（同为 steps=20、同片段、同 steps） | **84–91 s/音符** |

- **【已确认事实】** 本次渲染期间 CPU 负载持续 85–90%，内存可用 814–1152 MB
- **【高可信推测】** 差异来自**其他进程抢占 CPU**，而非颤音代码开销（颤音是 65 帧的 numpy 运算，微秒级）
- **【未验证】** 未做 CPU 归属统计，无法确认具体是哪个进程

---

## 6. 事实 / 推测 / 未验证

### 6.1 已确认事实

- 补丁 v2 已实施，SHA `91041cee…`，608 行，CRLF
- 17 项 + 2 项附加静态验证全部 PASS
- 颤音幅度实测 14.9947 cents，中心偏移 0.0053 cents，最小 F0 388.62 Hz
- `vib_on=False` 时输出与输入完全相同
- 2 次渲染尝试均未产出 WAV（1 次代码错误、1 次超时）
- 超时保护阈值 290 s，实际 356.89 s，完成 4/5 音符
- `src/engines.py` 已还原，SHA `072839f2db4f6ee7…` 与原始一致
- 全程未安装、未下载、未关闭任何进程、未修改 `E:\svs`

### 6.2 高可信推测

- 本次渲染慢于 Step2 约 4 倍，原因是外部 CPU 抢占（负载 85–90%），不是颤音引入的开销
- 若在同等负载下完成 5 个音符，预计需要约 **440–460 s**，超过当前 290 s 超时阈值

### 6.3 低可信推测

- 颤音本身对渲染耗时的贡献可以忽略（未单独测量，但与算法复杂度一致）

### 6.4 未验证问题

- **颤音是否改善自然度**——完全没有音频，无法判断
- 颤音是否引入抖动感/量化台阶感——需要音频
- 相同代码在低负载时能否在 290 s 内跑完——未验证
- 84–91 s/音符 的具体归因（哪个进程吃 CPU）——未统计

---

## 7. 用户试听反馈（待填写）

> **没有音频可听**。以下字段留空。

- 自然度：
- 颤音是否明显：
- 是否出现抖动感：
- 是否出现刺耳：
- 是否出现轰鸣：
- 是否出现断裂：
- 是否改善：
- 其他听感：

---

## 8. 下一步建议（仅建议，未执行）

| 优先级 | 建议 | 说明 |
|---|---|---|
| **P0** | **先解决 CPU 抢占再重试渲染** | 需要用户同意关闭/暂停部分程序（如浏览器），把负载从 89% 降下来。当前每音符 84–91 s，Step2 时为 22 s |
| P1 | 提高超时阈值（需批准） | 当前 `max_seconds=290`；若负载不变，5 音符需 ~450 s。但单纯放宽阈值会让单次渲染占用更久 |
| P2 | 减少音符数（需批准） | 例如只渲染**前 2 个音符**（3.0 s → 1.5 s），可在 180 s 内完成，仍够判断颤音是否可闻 |
| P3 | 保留现有补丁，暂不渲染 | 补丁已验证正确，可随时复用 |

**不建议**：在负载 89% 的情况下重复渲染、放宽阈值后直接跑 5 音符、或把颤音与其它修改混在一起做。

---

## 附录：本阶段文件清单

| 文件 | 用途 |
|---|---|
| `backup/engines.py` | 原始源码备份（SHA `072839f2…`） |
| `modified_source/engines.py` | v2 补丁后源码（SHA `91041cee…`） |
| `validation/static_validate.py` | 17+2 项验证脚本 |
| `validation/static_validation.json` | 验证结果（PASS） |
| `validation/patch_meta.json` | 补丁元数据（含 SHA、参数、修订记录） |
| `validation/line_merge_diagnosis.json` | 后台 agent 发现 v1 `@staticmethod` 缺陷的分析 |
| `validation/simulation_validation.json` | 离线模拟渲染路径验证 |
| `logs/render_log.json` | 本次渲染完整日志（含逐音符耗时、内存、负载） |
| `logs/render_once.py` | 渲染驱动脚本（含内存/超时保护） |
| `reports/stage3_step5a_vibrato_experiment_report.md` | 本报告 |