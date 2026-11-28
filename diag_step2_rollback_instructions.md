# 回滚说明（rollback_instructions.md）—— Stage 3 第二步

## 0. 先确认要回滚到什么

| 目标状态 | 需要的文件 | 位置 |
|---|---|---|
| **本次修改之前（推荐基线）** | `engines.py`（24190 B，SHA256 前32 `4313A9F85C3AA719842194E69095D2CE`） | `stage3\stage3_step2_backup_2\src\engines.py` |
| Stage 3 第一步之前 | `engines.py`（22116 B，旧 `_write_wav` 满刻度归一 + 无 tail_trim/电平字段） | `stage3\stage3_step2_backup\src\engines.py` |

**注意**：`stage3\stage3_step2_backup_2\src\engines.py` 已经**包含第一步（P0-1 电平）的修改**，本阶段只在其上加了 P0-2 交叉淡化、P1 取整方向与日志字段。回滚到 `_backup_2` = 保留第一步电平修复，撤销本阶段的交界/时间轴改动。

## 1. 回滚 `src/engines.py`（唯一被改的项目源码）

```powershell
$M = 'C:\Users\730\.dsh\dsh_orb\svs-research'
$src = Join-Path $M 'stage3\stage3_step2_backup_2\src\engines.py'
$dst = Join-Path $M 'src\engines.py'

# 建议：先把当前（已修改）版本再存一份，便于日后复查
Copy-Item $dst (Join-Path $M 'stage3\step2\engines_modified_STAGE3S2.py')

Copy-Item $src $dst -Force
(Get-FileHash $dst -Algorithm SHA256).Hash.Substring(0,32)   # 应为 4313A9F85C3AA719842194E69095D2CE
```

回滚后**必须删除陈旧的字节码缓存**，否则可能读到旧的 `.pyc`（时间戳/大小不匹配时 Python 会自动重建，但显式删除更稳妥）：

```powershell
Remove-Item (Join-Path $M 'src\__pycache__\engines.cpython-313.pyc') -ErrorAction SilentlyContinue
```

## 2. 回滚"彻底到第一步之前"

只在**你明确要求撤销第一步电平修复**时执行：

```powershell
Copy-Item (Join-Path $M 'stage3\stage3_step2_backup\src\engines.py') (Join-Path $M 'src\engines.py') -Force
Remove-Item (Join-Path $M 'src\__pycache__\engines.cpython-313.pyc') -ErrorAction SilentlyContinue
(Get-FileHash (Join-Path $M 'src\engines.py') -Algorithm SHA256).Hash.Substring(0,16)  # 对照备份文件
```

## 3. 本阶段新增文件的处理（按需，**不要删历史文件**）

本阶段产物都在 `stage3\step2\` 与 `stage3\step3...` 之外，删除其中任何一个**都不会影响**历史报告 / WAV / 基准：

- 只想撤销"修复后音频"：删除 `stage3\step2\render_once\` 整个目录（含 wav + 5 个 .npy + render_summary.json）。这是**本阶段新渲染的音频，不是基准**，删除不违反"不删除历史 WAV"（基准在 `out\`）。
- 只想撤销工具：删除 `stage3\step2\step2_analysis.py`、`f0_validate.py`、`check_xf_applied.py`、`render_once.py`。
- **不要删除**：`stage3\stage3_step2_backup*\`（备份本身）、`out\*.wav`、`stage3\*.json / *.wav / *.py`、`audio_diagnosis.md`。

## 4. 绝对不要做的事

- ❌ 用本阶段的 `render_once.py` 再跑一次（会覆盖 `render_once\` 下的同名 WAV；脚本已内置"目标已存在则拒绝执行"的保护，但直接改路径绕过会破坏"只渲染一次"的约束）。
- ❌ 把 `out\面包会有的_steps40_short.wav` 换成本次新渲染的文件——**不要覆盖基准音频**。
- ❌ 回滚时改动 `E:\svs` 下任何文件（本阶段从未写过那里）。
- ❌ 回滚后自动重新渲染——需要你再次明确授权。

## 5. 回滚后的自检（只读，不渲染）

```powershell
cd 'C:\Users\730\.dsh\dsh_orb\svs-research'
python -m py_compile src\engines.py
python -c "import sys; sys.path.insert(0,'src'); import engines; print(engines.PEAK_CEILING)"
```

- 回滚到 `_backup_2` 时：`engines.PEAK_CEILING` 仍存在（第一步电平修复仍在），但渲染报告里不会再出现 `crossfade` / `timeline` 字段。
- 回滚到 `_backup` 时：`engines.PEAK_CEILING` **不存在**（会抛 AttributeError），因为那时还是 `peak > 0.999` 的满刻度归一。
- 不想渲染又想做"烟囱测试"：可在 Python 里构造 1 秒正弦并调用 `engines._write_wav`，检查 peak ≈ 0.8913（见 `stage3\step2\p01_offline_result.json` 的 `writeWavInfo`）。
