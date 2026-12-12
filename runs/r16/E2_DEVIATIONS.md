# E2 偏离记录（实现层；不改预注册文本）

- **2026-12-08 MiniCPM4-8B 加载失败**（`trust_remote_code` 未设置，transformers 拒绝加载自定义建模代码）。
  处置：对 `openbmb/*` 模型加载加 `trust_remote_code=True`——与 X2（`runs/r15/x2_run.py`）加载同一模型的方式一致。
  提示词、解码与判定规则不变。
