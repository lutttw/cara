# E1 预注册 — 第二真实体裁的有监督适配与校准门（SciERC）

落盘时间：2026-12-08（训练与任何测试划分金标读取之前）。本文件 sha256 落盘为 `E1_PREREG.sha256`；
正式运行脚本（`e1_infer.py --split gate`、`e1_score.py --formal`）须带 `--prereg-sha` 并与本文件哈希核对，不一致即拒绝运行。
冻结后不改本文件；偏离一律写 `E1_DEVIATIONS.md` 并带时间戳。

## 1. 目的与定位

run 11（V17）在 CoNLL-2003（新闻线）上以有监督适配拿到了唯一的真实文本五条件证书。本运行回答：
换一个有公开金标的真实体裁——**科学文献摘要（SciERC, Luan et al. 2018）**——同一配方是否仍能过门。
这是评审建议（R3 的增强版 / 处理编辑方案 E1）的执行；**它不提供目标体裁（需求文档）的证据**，论文 §5.4/§5.5 的既有范围声明不变。

## 2. 数据（只读输入；哈希在 E1_DATA_MANIFEST.json）

- 语料：`<source-tree>/data/scierc/processed_data/json/{train,dev,test}.json`（JSON-lines；每篇：sentences（句内 token 列表）、ner（逐句 [起,止,类型]））。prep 时记录三文件 sha256 与篇数。
- 合成参照：`<source-tree>/data/docs_scierc_mixed.jsonl` 中 `real == false` 的 20 篇（2026-12-05 迁移探针同一批参照，种子 2026+1；词表只取 train split；构造金标随行）。
- 指南：`<source-tree>/src/g_scierc_b0.md`（仅类型定义，无示例的迁移指南）逐字拷贝为 `guideline_b0.md`，哈希入清单。

## 3. 模型、提示与解码（冻结）

- 模型：`Qwen/Qwen2.5-7B-Instruct`，bf16，本地缓存（HF_HOME=<cache>/hf_cache）。
- 提示：system = `guideline_b0.md` 全文；user = `请标注以下需求文档（共 N 句）：\n\n[1] 句1\n[2] 句2 …\n\n按指南的行格式输出（E|类型|文本 与 R|头|尾|关系类型），不要输出其他内容。`（与 2026-12-05 迁移探针的 run_repair.build_user 逐字一致；本文只评实体级）。
- 解码：贪心（do_sample=False），max_new_tokens=900。解析：`E|类型|文本` 行（strip、去反引号，三段且首段为 E）。

## 4. 两臂

- **D0（未修复）**：基础模型，无适配器。
- **ADAPTED（适配）**：同一提示，基础模型 + LoRA 适配器（在 train split 金标上训练，见 §5）。

## 5. 训练（冻结）

- 数据：train split 350 篇，逐篇一条样本；目标 = 金标实体行（`E|{type}|{text}`，文本 = tokens[s:e+1] 以单空格连接并 strip，跳过空文本；按 (text.lower(), type) 去重保首现，文档内顺序）。与探针金标构造同构。
- LoRA：r=32，alpha=64，dropout=0.05，目标模块 [q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj]。
- 优化：AdamW lr 1e-4，cosine，warmup 10 步；epochs 3；per-device bs 2 × grad-accum 8（有效 16）；max_len 1600（截断右侧）；loss 只计完成部分；种子 20261208；bf16。
- 产物：`e1_ckpt/`（正式）；训练日志逐 10 步记 loss。

## 6. 试跑（正式之前；不入任何读数）

1. 训练机制：20 篇子集、6 个优化步，产物弃置 `_pilot/`。
2. 推理：dev split 按 sha256(text) 序前 3 篇 × 两臂共 6 次调用；成功判据 = ≥5 次解析出 ≥1 条实体。只用 dev，不触 test。

## 7. 门划分（test 文本读取，金标不读）

test split 各篇文本 = `'\n'.join(' '.join(sentence_tokens))`；按 sha256(text) 升序排列，**前 20 篇 = 门**。
划分构造只读文本算哈希；test 的 ner 金标只在打分时读取并记访问日志。划分文件 `e1_gate_split.json` 记每篇哈希与排序规则。

## 8. 读数与判定（冻结；镜像 run 11 的读法，单标注者口径）

对两臂分别计算（参照 = §2 的 20 篇合成参照；实体项 = (规范化文本, 类型) 去重；strict = 规范化文本与类型全等，贪手一对一匹配；与发布评分模块 eval_v2 同函数）：

- (i) η = ADAPTED 在参照上的总偏离数 / D0 在参照上的总偏离数；偏离数 = Σ_d (|pred_d| + |gold_d| − 2·strict_match_d)。过 = η ≤ 0.5。
- (ii) 参照上 strict set-F1 的文档均值 ≥ 0.85。
- (iii) ADAPTED 的 spurious 计数与 omitted 计数均不超过 D0 的对应计数（参照上）。
- (iv) 退化护栏 = Σ|pred| / Σ|gold|（参照上）≥ 0.7。
- (v) 校准门：门 20 篇真实金标，strict set-F1 的均值、样本 SD，单侧 95% 下界 LB95 = mean − t(0.95,19)·SD/√20（t = 1.729106）；**LB95 ≥ 0.85**，只读一次。

判定：五条全过 → 该配置在 SciERC 上获得证书；任一不过 → 拒绝，写明不过的条件与读数。两臂的门读数都报告；D0 的门读数只作对照，不参与判定。
**不重跑、不换批、不改阈值、不做事后重分类**；结果无论过与不过都如实入稿（§5.4 一段 + 补充材料记录）。

## 9. 本运行不确立什么

目标体裁（需求文档）的证据仍缺；这是第二个真实体裁、与 run 11 同样的有监督适配形态；gold-free 修复的迁移失败记录（0.449 对 0.534）不因此改变。

## 10. 访问日志

`E1_ACCESS_LOG.txt`：每次脚本运行追加（时间、动作、读了什么）。test 金标的读取只允许发生在 `e1_score.py --formal`。
