# 项目总览（SVS-Agent）

## 一句话

用一台 2014 年的低配电脑 + 免费开源模型，让 AI 能按指定旋律和歌词唱出中文歌声。

## 技术栈

- **声学模型**：Qixuan（绮萱）v2.7.0 DiffSinger，ONNX，267 MB
  - 架构：Muon 优化器 + LYNXNet2 骨干（据发布说明）
  - 输入：tokens / languages / durations + f0 / breathiness / voicing / gender / velocity + depth / steps
  - 输出：mel [1, F, 128]
- **声码器**：openvpi `pc_nsf_hifigan_44.1k_hop512_128bin_2025.02`，ONNX，54 MB
- **推理**：onnxruntime CPU，Python 3.13，numpy
- **未接入**：`dsdur`（时长）/ `dsvariance`（方差）/ `dspitch`（音高）三个模型 —— 它们在声线库里存在，但项目未调用

## 数据流

```
song.json（歌词+音符）
  → phonemize.py（拼音→音素→ID）
  → engines.py note_plan()（每音符规划 durations / f0 / voicing）
  → acoustic.onnx（逐音符前向，输出 mel）
  → vocoder.onnx（mel + f0 → wav）
  → _write_wav()（去DC + 峰值限幅 -1 dBFS）
```

**关键结构缺陷**：每个音符**独立前向**，模型不知道下一个音；`sum(durations)` 被钉死等于音符 slot，输出长度恒等于音符时长。

## 当前状态

能跑通、音高准确（误差 ≤3.1 cents）、电平已修好。但**音质不合格**：用户听感为「轰鸣 + 刺耳 + 元音辅音不自然 + 音量跳变」。

根因方向已定位到**条件输入造假**（f0 常数、voicing 三档、breathiness 全 0），尚未验证。

## 成本

0 元。所有模型与工具均为开源免费，无云服务、无付费 API。