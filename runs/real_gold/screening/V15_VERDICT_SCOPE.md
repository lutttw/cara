# V15_VERDICT_SCOPE — `V15_VERDICT.json` 的范围与勘误说明（sidecar，判决件本身不改）

写于 2026-12-05（REVISION_PLAN r8 / R8-016）。本文件只说明判决件的适用范围与两处遗留，不改变任何读数。

## 1. 这份判决是什么

- **运行**：V16 之前的 run 10 —— E4a，在一份全新的 CUAD 门（`v13_split.json` 的 spare 区，k = 20）上按协议统计量做的一次校准门演练。
- **标注者**：**单一本地模型** `Qwen/Qwen2.5-7B-Instruct`（bf16）。作者 2026-12-04 令（Amendment 4）：停止 qwen3-8b / llama3.1-8b / phi-4-mini 的推理，门以 qwen2.5-7b 单模型完成；qwen3-8b 已产出的 116 条呼叫隔离封存，不参与评分。
- **统计量**：41 类文档级 strict set-F1（条目 = (类目, 归一化片段)，逐字相等计 TP），门 = mean − t(0.95,19)·SD/√20 ≥ 0.85。
- **判决**：**REJECT**。strict 篇均 **0.1339**（SD 0.0653，**LB95 0.1087**）；透明项 U-presence 0.8378（LB 0.8063）、U-fuzzy 0.7951（LB 0.7553）、U-exact 0.7183（LB 0.6685），三个口径均不过线。

## 2. 遗留一：`fusion` 字段是 Amendment 3 的旧文本

判决件的 `fusion` 字段写的是"across-model presence >=2/4 … span union of present models"，这是 Amendment 3 的四模型团队融合规则。**实际执行的是 Amendment 4 的单模型规则**：模型内 3 采样（T = 0 / 0.5 / 0.5）支持 ≥ 2 投票 + 跨块并集，**没有跨模型融合**。

证据：判决件 `per_model` 下只有 `qwen2.5-7b` 一个条目，且其 strict 与 U-fuzzy 读数与顶层读数逐位相同。

**引用口径**：本判决是**单模型配置**的门读数，不是团队融合读数。团队融合版本未完成。

## 3. 遗留二：只行使了条件 (v)

- E4b（审计双臂 audit_d0 / audit_demo）**未运行**，输出文件不存在。因此条件 (i) η、(ii) 审计参照准确率、(iii) 单调、(iv) 退化比在本运行中**没有操作数**；完整证书不发行。
- 正确表述：run 10 是"一次校准门（条件 (v)）的演练，判决为拒绝"；不能写成"完整协议演练"。主稿 S7.6 标题中的 "full-protocol exercise" 应相应限定。

## 4. 时序披露：盲结构审计在评分之后补跑

| 时间 | 事件 |
|---|---|
| 2026-12-03 19:54 | GPU 预检：无计算进程，启动 E4a gate 推理 |
| 2026-12-03 19:55 / 19:59 | 两次重新冻结（`v15_run.py` 的设备映射与 dtype 写法、SDPA 内核强制），均在**零预测**存在时进行 |
| 2026-12-04 | Amendment 4：改单模型评分；qwen3-8b 输出隔离封存 |
| 2026-12-04 15:37:11 | **唯一一次门金标访问**（单次评分）→ `V15_VERDICT.json` |
| 2026-12-04 20:59:48 | 盲结构审计 `v15_audit.py` **补跑**（链式驱动在 gate 阶段被作者中止后直接评分，审计晚于评分） |

审计只读预测 jsonl 的行数与解析率，不访问任何金标，也不修改预测或判决：门区 240 行、无缺失；**解析失败 452 / 1,389 行（32.5%）**。该审计晚于评分这一事实不改变判决（它不产出任何进入判决的量），但不满足"冻结后、评分前"的预注册顺序，如实披露。

## 5. 这份拒绝说明什么，以及还没查清什么

- **确定的事实**：门区预测中 32.5% 的输出行（452 / 1,389）无法按 `CATEGORY|passage` 解析；文档级 strict set-F1 塌到 0.13；同一批预测的存在性口径仍有 0.84。
- **未核实的地方**：解析失败的原因没有逐行归因。多行片段（续行不匹配单行模式）、超长合同在 2,000 token 生成上限处被截断、或模型偏离输出格式，三者都可能，本 sidecar 不对原因下结论。
- **与 v14 的关系**：v14（多片段格式的 strict 重跑，LB 0.1355）与本运行是两次独立的门演练，读数相近；两者的失败形态是否相同，需要逐行对照后才能断言。

## 6. 写作时的引用句（建议）

> Run 10 exercised the calibration gate only: a single local 7B model on 20 fresh contracts, rejected under the protocol's strict statistic (lower bound 0.109) and under the presence (0.806) and fuzzy (0.755) readings; the audit arms were not run, so conditions (i)–(iv) carry no operands for this run.
