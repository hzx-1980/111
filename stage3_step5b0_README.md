# SVS-Agent Stage3 Step5-B0 — Voicing 平滑静态可行性研究

**状态：纯只读静态研究已完成。零改码、零推理、零渲染、零 ONNX 加载。**

## 一句话结论

**三选一 = C：建议补充证据后再决定。** 当前三档 voicing 确有 **7 项明确问题（M1–M7）**，
但决定"该不该平滑 / 多宽"的三个前提（`use_voicing_embed` 结构、值域归一化、训练分布过渡宽度）
**全部未验证**（本地无 DiffSinger 源码与文档，且本阶段禁止读 ONNX 图）。

## 最关键的三个发现

1. **`1.0` 是 `else` 兜底，不是元音判定**（`engines.py` L228–L229）。`zh/w`、`zh/y`、`zh/y0`
   在声线库里是 `fricative`，却拿到 **1.0（完全浊音）** —— 3 处分类错配。
2. **本曲真实命中**：音符 3「有」= `['zh/y','zh/iu']` → **65 帧全部 voicing = 1.0，零阶跃**。
3. **`zh/ng` 在声线库里不存在**（只有 `en/ng`）→ L223 的 `ng` 分支对中文**永不命中**；
   且声线库分类只有 `vowel/fricative/liquid`，**没有 nasal 类** —— `0.55` 是项目自造的档位。

## 目录

| 路径 | 内容 |
|---|---|
| `reports/stage3_step5b0_voicing_smoothing_feasibility_report.md` | 完整报告（含 15 问作答 + 十二节） |
| `source_snapshot/engines.py` | 源码只读快照（与原文件逐字节相同，SHA `072839F2…5f8f84`） |
| `diagnostics/diag_voicing_static.py` | 诊断脚本（只读、零模型） |
| `diagnostics/static_summary.json` | 总摘要（含 `session_created`/`onnx_imported` 自检） |
| `diagnostics/voicing/` | 逐帧 voicing 曲线、阶跃位置、取值统计、源码溯源 |
| `diagnostics/model_config/` | dsconfig 全量 kv、dsvariance 配置、音素 `type` 对照 |
| `diagnostics/f0_relation/` | f0 与 voicing 的逐帧关系 |
| `diagnostics/breathiness_relation/` | breathiness 与 voicing 的独立性核查 |
| `archives/SVS-Agent-Stage3-Step5B0-Voicing-Feasibility-Package.zip` | 交付包（不含模型权重/声线库/音频） |
| `manifest.json` | 每文件 SHA256 |

## 复现

```powershell
$py = "E:\Python313\python.exe"
& $py experiments\stage3_step5b0\diagnostics\diag_voicing_static.py
```

脚本只 import `engines` 并调用 `plan()`（纯音素化 + 帧算术），**不调用 `_sessions()`**，
但为防万一，运行前请确认工作目录不包含会被 import 时触发的副作用。

## 行为声明

| 项 | 是否 |
|---|---|
| 修改源码 | **否**（SHA 前后同为 `072839F2…`） |
| 创建 ONNX Session | **否**（脚本自检 `session_created: false`） |
| 运行推理 | **否** |
| 渲染音频 / 生成 WAV | **否**（ZIP 内无音频） |
| 修改 `E:\svs` | **否**（只 stat + read） |
| 安装 / 下载 | **否** |
| 修改公开资料库 | **否** |

## 不含

模型权重、声线库本体、任何音频、任何用户数据。
