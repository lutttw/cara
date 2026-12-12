# RES2 — 判读：ChineseResume 监督适配 + test 活门（**PASS**）

- 运行时间：2026-12-12，按 prereg（sha256 `99130c1a…`）执行；无偏离。
- 结果：**k=100，mean = 0.9434，SD = 0.1791，t(0.95,99)=1.660，下界 = 0.9137 ≥ 0.85 → PASS**
- 记录件：`RES2_TRAIN_LOG.json`（87 步、3 epochs、loss 尾部）、`test_annotations.jsonl`（100 篇）、`RES2_GATE_RESULT.json`（逐文档 F1）

## 一、这条记录在论文里的位置

- 设计与论文 run 11（CoNLL-2003 完整证书）**同构**：同一指南、同一 Qwen2.5-7B、同款 LoRA（r=32/α=64、lr 1e-4、3 epochs、bs1×accum16）、同一严格评分与门谓词；换的只是语料（中文简历 NER，ChineseResume/ResumeNER 标准基准）与门样本（test 100 篇，哈希种子冻结）。
- 数字对照：CoNLL run 11 = 0.926（下界 0.909，k=100）；RES2 = 0.9434（下界 0.9137，k=100）。同量级，符合"易任务 + 监督适配"的预期。
- **性质声明**：这是**监督适配路径**的活门 PASS，与 CoNLL 证书同性质（程序性结果，不是构造环在真文本上闭合）。写作必须按 S3-W6 的诚实口径表述：证明的是"条件集与门在中文真实文本上可满足、可运行"，不是"金标无关修复在中文上成功"。金标无关路径的证据是 E1 + RES1 的两次真实拒绝。

## 二、与 E1/RES1 组成的三点证据

| 记录 | 语料 | 路径 | 判定 |
|---|---|---|---|
| E1 | HacRED（中文真实，40 篇） | 金标无关（指南+示例） | 12/12 REJECT（下界 0.294–0.593） |
| RES1 | ChineseResume dev（中文真实，60 篇） | 金标无关（2 示例+四模型融合） | REJECT（融合 0.775，下界 0.714） |
| RES2 | ChineseResume test（中文真实，100 篇） | 监督适配（LoRA） | **PASS（0.9434，下界 0.9137）** |

三点合起来回答 TALLIP 评审的 F1/R1：**中文真实文本上，协议会拒（两次，归因到命名缺陷），也会过（一次，监督配置）；门不是只会说 no 的机器。**

## 三、入稿建议（W7 用）

新增小节（建议紧随 CoNLL 证书之后，§5.4 或 §5.5）：
> "A second real-text gate exercise runs on Chinese data. Adapting the same 7B annotator with LoRA on the ChineseResume training split (463 résumés, 3 epochs) and gating it on a pre-registered 100-document test sample (hash-ordered, seed fixed before training) yields a strict set-F1 of 0.943 (one-sided lower bound 0.914, k = 100): the condition set and the calibration gate are satisfiable on Chinese real text by a supervised configuration, as they were on CoNLL-2003 (0.926, bound 0.909). The two gold-free live exercises on the same day's revision record — HacRED, 12/12 rejected, and ChineseResume dev, fused 0.775 rejected — locate the boundary honestly: on real Chinese documents the constructive-reference repair does not by itself reach the floor, and the gate withholds; the supervised path is what closes."
（数字由 RES2_GATE_RESULT.json 与 E1/RES1 记录件打印；正式入稿时以脚本重印为准。）

## 四、合规声明

- 数据许可与来源：ChineseResume（ResumeNER）为公开中文 NER 基准（Lattice LSTM 等文献使用），标注惯例按数据集自带金标；resume_codebook 见 `<evidence-tree>/<screening-tree>/r3/resume_codebook.md`。
- 训练集 = dev 463 篇；门样本 = test 100 篇（与 RES1 的 dev 门样本无重叠）；test 未参与训练或调参。
- 预注册、脚本与记录齐备；无偏离。
