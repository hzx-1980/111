# SVS-Agent 公开资料库（README）

这是一个**只读静态资料库**，用于把 SVS-Agent 项目的完整上下文提供给外部 AI（如 ChatGPT）阅读。

## 目录

- `index.html` —— 网页导航（手机友好，无 JS）
- `AI_CONTEXT.md` —— **AI 应首先阅读**的上下文汇总
- `project_overview.md` —— 项目总览
- `timeline.md` —— 发展时间线
- `manifest.json` —— 机器可读的文件清单
- `reports/` —— 各阶段报告
- `diagnostics/` —— 诊断数据与记录（含 stage3/step2、step3、step4）
- `source_snapshot/` —— 判读用的源码只读副本
- `configs/` —— 配置文件

## 说明

- 所有文件均为**原始文件的只读副本**，内容未做删改。
- 二进制文件（WAV / zip / npy / USTX / MIDI）**未转换**，仅在 `manifest.json` 的 `skipped_binary` 中登记路径与大小。
- 无 JavaScript、无第三方追踪、无登录要求。
- 项目为非商业个人学习项目，总花费 0 元。

## 给 AI 的读法

1. 先读 `AI_CONTEXT.md`
2. 需要细节时按其中的「重要文件索引」点开对应 `.md`
3. 需要机器可读清单时读 `manifest.json`
4. 注意：报告中的「推测」与「事实」已分级标注，请勿混用
