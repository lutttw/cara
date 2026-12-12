# ND4 / E1 — 预注册：HacRED 活门演习（condition (v) 首次真实运行）

- 时间：2026-12-12（冻结于任何读数生成之前；干跑 2 篇仅核类型方案，未产生门判定）
- 目的：把论文只"仿真"过的条件 (v) 校准门在真实中文文档上**实跑**一次。对应 TALLIP 评审 R1（F1）：S1-W2 / S3-W2 / S5-C1。
- 问题：给定 HacRED 40 篇真人验证金标文档与探针的 12 个（指南臂 × 模型）配置，活门判定是什么？

## 输入（逐件哈希见 INPUTS.sha256）

| 文件 | 角色 |
|---|---|
| `<source-workdir>/<source-tree>/data/docs_hacred_mixed.jsonl` | 40 篇真文档（HacRED 人工验证金标，原生类型方案：人物/文学作品/时间/地点类等）+ 20 篇合成参照；`real` 标记 |
| `<source-workdir>/<source-tree>/results/hc_d0.jsonl` | 4 模型 × 60 篇标注（d0 臂 = 定义型指南） |
| `<source-workdir>/<source-tree>/results/hc_b6.jsonl` | b6 臂（手写示例） |
| `<source-workdir>/<source-tree>/results/hc_rand.jsonl` | rand 臂（金标示例；参照读数排除两篇演示文档 REF-HACRED-711/705） |
| `<source-workdir>/<source-tree>/src/g_hacred_{b0,b6,rand}.md` | 三条指南原文 |

## 分析脚本

`experiments/ND4/gate_live.py`，sha256 = `9f78a20841a674ed9b82ebb1a0c8d7632b20f09f3890c285d247f67bccacecb9`
评分函数**逐字复用探针分析器**（`analyze_c1.norm`、`eval_v2.dedup/match_count/f1_of`、`detect_bench.match_pairs`），与 `HACRED_TRANSFER.json` 的定义完全一致（逐文档严格集合 F1，实体层）。

## 设计（冻结）

- **被试**：12 个配置 = 4 模型（qwen2.5-7b / qwen3-8b / llama3.1-8b / falcon3-7b）× 3 臂（d0 / b6 / rand）。
- **金标**：HacRED 人工验证金标，原生类型方案（不映射到六类方案——上一轮教训：混用六类 = 结构性 0）。
- **门样本**：全部 40 篇真文档（k = 40 ≥ 条件 (v) 的下限 20）。
- **主判据（condition v）**：单侧 95% 下界 = mean − t(0.95, 39)·SD/√40 ≥ 0.85 判 PASS，否则 REJECT。逐配置给判定。
- **副读数**：每配置的参照读数（20 篇合成参照，rand 臂排除演示文档）+ 参照读数是否 ≥ 0.85 的计数（"多少读数本可通过"）。
- **不新跑推理**：仅复算既有标注输出（这正是"门只被仿真过"的缺口所在）。
- **判读纪律**：PASS 与 REJECT 均可发表——REJECT 须按 S7.3 失败解剖归因（金标噪声/配方/评分规则），不得外化为"门无责"。

## 预注册预期（供事后对照）

- 探针读数显示真实 F1 均值 0.36–0.65，远低于 0.85；据以预期 **12/12 REJECT**。
- 同时预期多数参照读数 ≥ 0.85（探针记录"十二个参照读数里十个过 0.85 地板"）。
- 若出现任何 PASS，或参照/真实排序出现与探针矛盾，按偏离记录处理并重新核查映射。

## 偏离记录

（冻结时为空；运行后如有偏离在此追加，带时间与理由。）
