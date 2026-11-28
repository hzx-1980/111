# Step5-A-R2 · A/B 身份对齐 JSON 的 Step2 源文件路径纠正说明

> 性质：**纯文档**。零推理、零渲染、零上传。
> 涉及文件：`stage3_step5a_r2_ab_identity_alignment.json`
> （原路径 `experiments/stage3_step5a_r2/diagnostics/ab_comparison/ab_identity_alignment.json`；
> 资料库扁平副本 `stage3_step5a_r2_ab_identity_alignment.json`，内容逐字节相同）

---

## 1. 问题

原 JSON 的 `step2_source` 段记录了 A 基线溯源时**查找 Step2 源文件的路径**：

```json
"step2_source": {
  "dir": "C:\\Users\\730\\.dsh\\dsh_orb\\svs-research\\experiments\\stage3_step2\\render_once",
  "exists": false,
  "files": []
}
```

这个目录**不存在**（原 JSON 自己也写了 `exists: false`）。真正被用于复算的文件在**仓库根目录**下的 `stage3\step2\`，不在 `experiments\stage3_step2\`：

```
C:\Users\730\.dsh\dsh_orb\svs-research\stage3\step2\render_once\s3s2_fixed_steps20_5notes.wav
```

> 同一处位置偏差在 R2 报告 §5.2 和 §12 第 1 项里已经指出过（「注意在仓库根目录，不在 `experiments\stage3_step2\`」）。本次是把这条纠正**落进 JSON 本身**，而不是只留在报告正文里。

---

## 2. 按规格 §九 的处理方式

**不删除原查找路径**，改为并列记录五组字段：

| 字段 | 内容 |
|---|---|
| `attempted_path` | 原查找路径（由原 `dir` 改名而来，**取值一字未改**） |
| `verified_path` | 经实测存在、实际用于复算的文件全路径 |
| `existence_status` | 两条路径的存在性实测结果 + 原记录自身所说的 `exists`/`files` |
| `file_identity` | 文件名、字节数、SHA256、样本数、时长、采样率、位深、声道 |
| `verification_evidence` | 判定依据（四条，含跨文件相关性佐证） |

另加 `correction_note` 字段，声明本次为**追加式**纠正。

---

## 3. 本次纠正的实测结果

| 项 | 值 |
|---|---|
| `attempted_path` 是否存在 | **False**（`svs-research\experiments\` 下没有 `stage3_step2` 目录） |
| `verified_path` 是否存在 | **True** |
| 文件名 | `s3s2_fixed_steps20_5notes.wav` |
| 字节数 | **330796** |
| SHA256 | `248f6819…`（完整值见 JSON 的 `file_identity.sha256`） |
| 样本数 | 165376 |
| 时长 | 3.75002 s |
| 采样率 / 位深 / 声道 | 44100 / 16 / 1 |

---

## 4. 没有改动的部分（重要）

- `identity` 段（B_raw vs B_experiment、B_raw vs B_comfort、A_baseline vs B_experiment、B_experiment vs B_comfort 的 gain / gainDb / resid_rms / resid_rel / exact_equal / max_abs_sample_diff）——**逐键比对与改前完全相同**；
- `alignment` 段（样本互相关、20 ms 包络 lag/corr、起音样本、`waveform_residual` 及其 note）——**逐键比对与改前完全相同**；
- 原字段 `dir` / `exists` / `files` 的**信息全部保留**（`dir` 改名为 `attempted_path`；`exists` / `files` 原值搬进 `existence_status.original_record_said_exists` 与 `original_record_said_files`）。

改前 / 改后 SHA256：

| 文件 | 改前 | 改后 |
|---|---|---|
| `ab_identity_alignment.json`（原路径） | `99780510bc5ee632…`（2250 B） | `aa63bf5815a55678…`（3848 B） |
| `stage3_step5a_r2_ab_identity_alignment.json`（扁平副本） | `99780510bc5ee632…`（2250 B） | 同上（逐字节相同） |

改前原始副本保存在 `experiments/stage3_step5a_r2/sync_backup/ab_identity_alignment.json`。

> **如实记录的插曲**：首次执行纠正脚本时，脚本误用了「已在内存中改过一次」的对象，把 `dir` 改名后又删掉了 `exists`/`files`，随后因 `KeyError: 'dir'` 中断（此时 JSON 已被部分改写）。已改为**从 `sync_backup` 的改前原始副本重建**后重跑，最终结果如本文件所述，`identity`/`alignment` 与改前逐键一致。

---

## 5. 复用时的注意事项

1. 引用该 JSON 里的 A 基线溯源结论时，应使用 `verified_path`，**不要**再去 `attempted_path` 找文件。
2. `file_identity.sha256` 可用于校验本地那份 Step2 源 WAV 是否就是当初用于复算的那一份。
3. 本纠正**不改变**任何测量结论：A 仍然是「Step2 前 66560 样本 × 0.227895（相关 0.99999999）」得到的无颤音基线。
4. A 与 B **仍来自不同批次渲染**，响度与时间对齐通过**不能**证明「除颤音外完全一致」。
