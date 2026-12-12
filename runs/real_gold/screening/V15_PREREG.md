# V15 预注册（第七轮 R2-W3 回应实验：E4a 团队真实门 + E4b 完整协议臂）

- 日期：2026-12-03；作者裁决：D1=D（全做）、D5=卡空即跑（DECISIONS_R7.md）。
- 目的：(a) 论文的廉价 7B–8B 团队在一个从未触碰的真实合同门上的单次预注册判决（回应 R2-W3 "7B 团队零真实金标证据"）；(b) 该团队的 D0/示范两臂在 20 篇金标审计文档上的完整协议操作数（回应 DA-C1 "(i)–(iv) 在真实文本从未行使"）。

## 0. 披露：为什么不是官方 test split

作者裁决要求"新门取 CUAD 官方 test split"。执行时核实：官方切分文件（test_separate_dicts.json，152 篇清单）在本机可达的全部已发布工件中不存在——GitHub 仓库（The-Atticus-Project/CUAD）根目录无此文件（仅 data.zip 全量包）、HF 数据集（theatticusproject/cuad）只暴露单一 train 分割。因此本预注册改用**runs 7–8 自己的预注册未触碰保留区**：`v14_split.json` 的 `remaining_spare`（290 篇，SHA-256(title) 升序，已排除 >100KB 与全部 burned/used 区）。该池中没有任何模型读过任何文档、任何运行没有访问过其金标。此替代与官方 test split 的差异如实记入稿件。

## 1. 切分（冻结前唯一决定）

- 池 = v14 `remaining_spare`（290 篇索引），按 SHA-256(title) 升序排序（与 v14 同一规则）。
- 上下文适配规则：context ≤ 80,000 字符（本地模型 30.5K 输入 token 上限的安全界）。
- **V15 gate = 排序后前 20 篇合格者**；**V15 audit = 其后 20 篇合格者**；其余保持未触碰保留区。
- 硬断言：与 v13/v14 的 gate/mine/validate/dev/burned 全部零交集；两两无重复。

## 2. E4a：团队 gate-only 真实门

- 模型（与主实验同一团队）：Qwen2.5-7B-Instruct、Qwen3-8B（enable_thinking=False）、Meta-Llama-3.1-8B-Instruct、Falcon3-7B-Instruct；transformers bf16、sdpa；HF 缓存（<cache>/hf_cache）离线加载。
- 提示词 = v14 PROMPT 逐字（多片段紧凑格式 CATEGORY|span / CATEGORY|ABSENT）；每类定义（问题文本 Details 字段）+ v13_demo.json 的 DEV-22 示范片段（37 类有示范，4 类无示范按 v14 同款退化句）。
- 3 采样 T=0, 0.5, 0.5；max_new_tokens=2000；输入截断 max_length=30500。
- 调用量：4 模型 × 4 块 × 3 采样 × 20 篇 = 960 次（本地 GPU，零 API）。
- 融合（冻结）：模型内每 (类,块) 归一化 span 计数 support≥2 保留、跨块并集（v14 规则）；跨模型 presence = ≥2/4 模型判存在；融合 span 集 = 存在模型 span 的并集。
- 认证范围：**全部 41 类**（无 reference halves → 无 contracted-out 判定；与 run 8 的 37 类范围差异如实披露）。
- 统计量：**主判据 = 融合输出的文档级 strict set-F1**，bar = LB95(t, 19 df) ≥ 0.85；透明项 = 融合 U-presence / U-fuzzy / U-exact、逐模型 strict 与 U-fuzzy、parse-fail 行数。
- 判决：V15_VERDICT.json（ACCEPT/REJECT），单次评分，访问日志逐行。

## 3. E4b：完整协议臂（audit 20 篇，金标按预注册访问）

- 臂：D0 = 同一提示词但删除全部示范片段；修复臂 = E4a 配置（带示范）。
- 调用量：2 臂 × 20 篇 × 4 块 × 3 采样 = 480 次。
- 操作数（audit 金标上，类目单元类比）：(i) η = 修复后/修复前总偏离（presence 单元级）；(ii) 修复臂 strict accuracy ≥ 0.85（audit 引用上）；(iii) 单调（spurious 不增、omitted 不增）；(iv) 退化守卫 ≥ 0.7（输出类目数 / 金标存在类目数）。
- 完整判决 = 五条件合取（条件 (v) 用 E4a 门）。这一步在真实文本上**首次**给出 (i)–(iv) 的操作数。

## 4. 程序纪律

1. 本文件 + v15_split.json + v15_run.py + v15_score.py 落盘后计算 SHA-256 → `V15_FROZEN_SPEC.json`（含自哈希）。
2. 盲结构审计（v15_audit.py）：完整性（4×20×4×3 / 2×20×4×3）、parse 失败率——**不读金标**。
3. 单次评分（v15_score.py --final）：唯一一次访问 gate/audit 金标，写入 `V15_HELD_ACCESS_LOG.txt`；产出 `V15_VERDICT.json`。
4. 评分后不得以任何理由重改统计量或范围；透明项与主判据同报。
5. 运行时序：E4a 推理（后台、断点续跑、逐文档追加写盘）→ E4b 推理（E4a 完成后串行）→ 盲审计 → 单次评分。

## 5. 预算与时序（D5 规则）

- 960 + 480 次本地调用，5090 上估计 8–24 小时；后台驱动 CREATE_NO_WINDOW，断点续跑。
- 起跑条件：`nvidia-smi --query-compute-apps` 无计算进程（起跑前/后各查一次并留档）。

## 6. Amendment 1（2026-12-03，作者裁定 A）：qwen3-8b 弃跑

- 现象：Qwen3-8B（enable_thinking=False）在 T=0.5 采样下系统性退化/挂起，53 次呼叫平均耗时 537s，输出无有效行。
- 裁定：弃跑（不改提示词、不改采样方案）；已完成 53 条呼叫隔离封存，不进入任何统计。

## 7. Amendment 2（2026-12-04）：E4a/E4b 本地团队阵容替换

- llama3.1-8b：权重可加载，generate 阶段在 RTX 5090 (Blackwell) 上挂死（各 attention backend 均试，含 FLASH/EFFICIENT/CUDNN）；36 条已完成呼叫隔离封存。
- falcon3-7b：`No available kernel`（Blackwell 无兼容 SDPA kernel）；0 条呼叫。
- 替代候选排查（均为本地模型库既有权重）：InternLM3-8B-Instruct 需 remote code（tokenizer 与 modeling 均为 2024 版），transformers 5.19 下原生级崩溃（无 Python 栈）；GLM-4-9B 同为老式 remote code，同类风险，未采用；phi-4 maxpos=16384 < 输入截断 30500，不满足上下文要求；Qwen2.5-14B bf16 27.5GB > 24GB VRAM。
- 换入（原生架构，transformers 5.19 官方支持）：
  - **gemma-3-12b-it**（model_type=gemma3，8-bit NF8 量化，本地 <model-weights>/paper2_models/gemma-3-12b-it）
  - **qwen2.5-14b-instruct**（model_type=qwen2，8-bit NF8 量化，本地 <model-weights>/04ie_models/qwen2.5-14b-instruct）
- 团队 = 3 模型（qwen2.5-7b bf16 已有 240/240 完成 + 上述两模型各 240 次）。
- 规则同步：E4a 呼叫量 960→720；跨模型 presence 由 ≥2/4 改为 **≥2/3**（数值上仍为 ≥2 模型，v15_score.py 逻辑不变，仅文档口径更新）。E4b 双臂（D0 无示范 / 修复带示范）各 240 次、共 480 次不变。
- 披露义务（写入 S7.6）：团队构成因硬件约束替换；两模型为 8-bit 权重量化（0.50.2 bitsandbytes NF8），qwen2.5-7b 为 bf16——量化差异如实披露；被弃模型的 89 条废呼叫（53 qwen3-8b + 36 llama）封存于 v15_cuad_gate_quarantine.jsonl，不进入评分。
- 冻结口径：本 Amendment 落盘 + 冒烟通过后重算 V15_FROZEN_SPEC.json 自哈希；此后不再变更。

- Amendment 2 补充（E4b 口径消歧）：预注册 E4b 原文 480 次 = 单模型臂（20 篇 × 4 块 × 3 采样 × 2 臂）。按原文执行：E4b 双臂仅用 qwen2.5-7b（bf16，无量化混杂），run/score/audit 三脚本已按 split 分流（gate 3 模型，audit 1 模型）。条件 (i)–(iv) 在单模型配置上测；条件 (v) 取自 E4a 融合团队门——混合口径如实披露于 S7.6。

## 8. Amendment 3（2026-12-04 终版）：原始 4 模型团队，Falcon3-7B → Phi-4-mini-instruct

- **Falcon3-7B 排除的精确根因（实证）**：其 config `head_dim = 256`，而 Flash / Efficient / cuDNN 三种 SDPA kernel 全部要求 head_dim ≤ 128（torch 警告原文：``head_dim should be no more than 128``）。假张量探针复现：head_dim=256 时三 kernel 全抛 ``No available kernel``；head_dim=128 时 cuDNN 正常。默认 math 后端在 16.7K tokens 需 13.15GiB 注意力矩阵 → OOM。属模型结构硬限制，不可修复。
- **替换**：**microsoft/Phi-4-mini-instruct**（Phi3 架构，head_dim=128，maxpos=131072，7.1GB，本地缓存完整）。16.4K tokens 大文档 forced 后端实测通过（571s，46 条合法 ``CATEGORY|span`` 行）。选择依据：head_dim=128 + 16K+ 上下文 + 新家族；同批落选：mistral-7b（大文档丢 ``CATEGORY|`` 前缀，格式漂移）、gemma3-12b（同 head_dim=256，math-only，16.7K 需 16.6GiB，8bit/4bit 均 OOM）、gemma3-4b（可用但非必需）。
- **最终团队（4 模型、4 家族）**：qwen2.5-7b（Qwen2，bf16）、qwen3-8b（Qwen3，enable_thinking=False）、llama3.1-8b（Llama-3.1）、phi-4-mini（Phi-4）。融合 **≥2/4（原始规则不变）**；E4a **960 次**；E4b 单模型臂（qwen2.5-7b）480 次不变。
- 后端统一 forced FLASH/EFFICIENT/CUDNN；全部 bf16、transformers 原生。
- **环境事故披露**：早期 qwen3-8b 退化（537s 均）与 llama3.1-8b 挂死系两个遗留 watchdog 驱动进程反复拉起竞争 GPU（已定位清除；无竞争环境下均正常）。废弃呼叫 90 条（53 qwen3-8b + 36 llama + 1 mistral）封存于 v15_cuad_gate_quarantine.jsonl，不参与评分。
- S7.6 披露：4 模型开源团队（7B/8B/8B/3.8B；Qwen2/Qwen3/Llama-3.1/Phi-4）单张 24GB 消费级 GPU；Falcon3-7B 因 head_dim=256 无可用 fused kernel 被替换为 Phi-4-mini；云端大模型在主文其它实验覆盖。

## 9. Amendment 4（2026-12-04，作者令）：gate 改用单模型 qwen2.5-7b 评分，其余模型终止

- 作者决定：停止 qwen3-8b（116/240 完成）/ llama3.1-8b / phi-4-mini 的推理，E4a gate 以 **qwen2.5-7b 单模型**完成（240/240 已全量）。原因：时间预算。
- 统计量不变：41 类文档级 strict set-F1，LB95(t,19) ≥ 0.85；**融合 = 单模型内 support≥2 投票 + 跨块并集，无跨模型门限**（fuse need=1）。
- qwen3-8b 已产出的 116 条呼叫隔离封存（v15_cuad_gate_quarantine.jsonl），不参与评分。
- 披露：E4 的门为单模型配置（非团队融合），S7.6 如实标注；团队融合版本未完成。
- **本次评分即唯一一次 gate 金标访问**（V15_HELD_ACCESS_LOG 单条记录）。E4b（audit 双臂）未跑，条件 (i)-(iv) 无操作数，完整证书不发行。
