# -*- coding: utf-8 -*-
"""stage3/check_vocoder.py — 只读：读声码器 ONNX 的输入/输出声明，核对 mel/f0 的维度约定

不跑推理，只解析计算图。回答两个问题：
  1. vocoder 的 f0 是「一维每帧 F0」还是「二维每帧 (f0, uv)」？
     本代码（engines.py L329-330）传的是 1×T 的一维 f0 —— 若模型声明 `[1, T, 2]`，
     那么 ORT 会把 f0 当作 [1,T] 去喂一个第二维=2 的输入，同时把 f0 的 0 当 uv 用。
  2. mel 的维数约定是否 128。
"""
import json
import os
import sys


def main(argv):
    path = argv[1] if len(argv) > 1 else r"E:\svs\vocoder_2025.02.onnx"
    import onnx

    m = onnx.load(path, load_external_data=False)
    out = {"path": path, "sizeBytes": os.path.getsize(path), "producer": (m.producer_name, m.producer_version),
           "inputs": [], "outputs": [], "opset": [f"{o.domain or 'ai.onnx'}:{o.version}" for o in m.opset_import]}
    for i in m.graph.input:
        dims = [d.dim_value if d.dim_value else (d.dim_param or "?") for d in i.type.tensor_type.shape.dim]
        out["inputs"].append({"name": i.name, "dims": dims,
                              "elem": onnx.TensorProto.DataType.Name(i.type.tensor_type.elem_type)})
    for o in m.graph.output:
        dims = [d.dim_value if d.dim_value else (d.dim_param or "?") for d in o.type.tensor_type.shape.dim]
        out["outputs"].append({"name": o.name, "dims": dims,
                               "elem": onnx.TensorProto.DataType.Name(o.type.tensor_type.elem_type)})
    # 找 Cast / Concat 之类对 f0 的处理（简单追踪 f0 的直接消费者）
    cons = []
    for n in m.graph.node:
        if "f0" in list(n.input) or "mel" in list(n.input):
            cons.append({"op": n.op_type, "name": n.name, "in": list(n.input), "out": list(n.output)})
    out["directConsumers"] = cons[:20]
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
