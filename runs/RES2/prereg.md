# RES2 — 预注册：ChineseResume 监督适配 + test 活门（Path B）

- 时间：2026-12-12（冻结于训练开始之前）
- 目的：Path B（A→B 的 B）——用与论文 run 11（CoNLL-2003）相同的**监督适配**路径，在中文基准上拿一次活门 PASS。
- 数据：ChineseResume（ResumeNER）dev 463 篇 = 训练集（全部）；test 477 篇 = 门样本池；
  门样本 = test 中 sha256(`RES2-20261212`+id) 排序前 100 篇（≥1 实体），见 `gate_selection.json`。
  **test 文档不参与训练、不参与任何调参**（无验证集早停；固定 3 epochs）。
- 指南：`RES1/g_resume.md`（8 类 + 边界 + 两篇金标示例），sha256 `7b32fc29…`
- 模型与训练（复刻 run 11 的 E1 训练器）：Qwen2.5-7B-Instruct + LoRA r=32/α=64/dropout 0.05（q,k,v,o,gate,up,down），lr 1e-4，cosine + 10 warmup，bs 1 × accum 16，3 epochs，maxlen 1024，completion-only loss，seed 20261212
- 推理：同一指南作为 system prompt，greedy，max_new 600，逐篇标注 100 篇门样本
- 评分：与 RES1 同规则——(text,type) 空白归一 + 一对一严格匹配，逐文档严格 set-F1
- **主判据**：单侧 95% 下界 = mean − t(0.95, 99)·SD/√100 ≥ 0.85 → PASS
- 判读纪律：PASS/FAIL 均按实报告；若 PASS，只主张"监督适配路径在中文基准上过门"（程序性证书，与 CoNLL 同性质，不冒充构造环闭合）
- 预期：ChineseResume 为易任务（Lattice LSTM 时代 F1≈0.948），7B + LoRA 通常 ≥0.90 → 预期 PASS
- 偏离记录：冻结时为空。
