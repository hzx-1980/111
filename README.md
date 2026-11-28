# SVS-Agent 公开资料库（README）

这是一个**只读静态资料库**，用于把 SVS-Agent 项目的完整上下文提供给外部 AI（如 ChatGPT）阅读。

## 当前阶段

**Stage3 Step5-A-R2 离线核验完成**（与 `AI_CONTEXT.md` 顶部「当前项目进度」一致）。

| 阶段 | 状态 |
|---|---|
| Stage 3 Step3（静态诊断） | 完成 |
| Stage 3 Step4（零渲染验证） | 完成（E1 因内存门槛跳过） |
| Stage 3 Step5-A（颤音实验） | **失败**（渲染超时，无音频产出） |
| Stage 3 Step5-A-R（2 音符复验） | **渲染成功**（1.5093 s / 48.96 s / 峰值 −1.00 dBFS）；源码已还原 |
| Stage 3 Step5-A-R2（离线核验） | **完成**：输入确有颤音；输出检测到 5.50 Hz 周期起伏，但**幅度低于输入端**（10.17 / 12.75 vs 约 15 cents） |
| 下一步 | **尚无获批的新渲染实验**（颤音方向暂时冻结） |

## 目录

- `index.html` —— 网页导航（手机友好，无 JS）
- `AI_CONTEXT.md` —— **AI 应首先阅读**的上下文汇总
- `project_overview.md` —— 项目总览
- `timeline.md` —— 发展时间线
- `manifest.json` —— 机器可读的文件清单（**每文件含 `sha256`**，为最新一版清点）
- 其余 `.md` / `.json` / `.py` —— 各阶段报告、诊断数据与源码只读快照，文件名前缀标明所属阶段（`stage3_step5a_*` = Step5-A，`stage3_step5a_r_*` = Step5-A-R，`stage3_step5a_r2_*` = Step5-A-R2）

> 说明：本站使用**扁平文件名**（所有文件都在同一目录），历史报告里提到的 `reports/`、`diagnostics/`、`source_snapshot/` 等子目录结构已展平为前缀命名。

## Step5-A-R2 阅读入口（下文顺序即为推荐阅读顺序）

1. **R2 离线核验报告**：`stage3_step5a_r2_offline_verification_report.md`
2. **R2 诊断 JSON**：
   - `stage3_step5a_r2_input_f0_recompute.json` —— 输入 F0 离线复算（稳态 14.995 / 14.997 cents）
   - `stage3_step5a_r2_output_f0_tracking.json` —— 输出 WAV 音高追踪与 5.5 Hz 拟合
   - `stage3_step5a_r2_wav_metadata.json` —— A/B/原始渲染的 WAV 元数据与 SHA256
   - `stage3_step5a_r2_ab_identity_alignment.json` —— A/B 身份、等响度、时间对齐
   - `stage3_step5a_r2_ab_identity_alignment_PATH_CORRECTION.md` —— **Step2 源文件路径纠正说明**（原记录路径不存在，实际路径见该文件）
   - `stage3_step5a_r2_library_readonly_check.json` —— 资料库只读核查结果
3. **上一阶段报告**：`stage3_step5a_r_vibrato_short_render_report.md`（Step5-A-R 渲染）、`stage3_step5a_vibrato_experiment_report.md`（Step5-A 失败）
4. **A/B 试听资料**（音频是独立二进制文件）：
   - `stage3_step5a_r_A_baseline_2notes.wav` —— 无颤音基线
   - `stage3_step5a_r_B_vibrato_2notes.wav` —— 有颤音实验
   - `stage3_step5a_r_ORIGINAL_render_-6.34dBFS.wav` —— 未归一化的原始渲染
5. **最新文件清单**：`manifest.json`（`archive_version`、`generated_at`、逐文件 `sha256`）

## 说明

- 所有文本文件均为**原始文件的只读副本**，内容未做删改（`AI_CONTEXT.md` / `README.md` / `timeline.md` / `index.html` / `manifest.json` 为资料库自身的维护文件）。
- **音频是独立二进制文件**，以原始字节上传（未做任何转码、重采样或归一化改动）；其余二进制（zip / npy / USTX / MIDI）**未上传**，仅在 `manifest.json` 的 `skipped_binary` 中登记路径与大小。
- **AI 没有试听，也不能声称听过这些音频**。所有听感结论都来自**用户本人**；用户对 Step5-A-R 的原话是 **「没啥改变」**（请勿改写为「确认无效」或「改善自然度」）。
- 无 JavaScript、无第三方追踪、无登录要求。
- 项目为非商业个人学习项目，总花费 0 元。

## 给 AI 的读法

1. 先读 `AI_CONTEXT.md`
2. 需要细节时按其中的「重要文件索引」点开对应 `.md`
3. 需要机器可读清单时读 `manifest.json`（可用其中的 `sha256` 校验下载到的文件）
4. 注意：报告中的「推测」与「事实」已分级标注（`[A]` / `[B]` / `[C]` / `[D]`），请勿混用
5. 注意：A/B 两份 WAV **来自不同批次渲染**，响度与时间对齐通过，但**不能证明生成条件只有颤音不同**
