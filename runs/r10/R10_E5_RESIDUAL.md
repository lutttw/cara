# R10 E5 — composition of the post-repair residual (selection set)

Scoring: released modules from `E1_release/staging/scoring` (`detect_bench.match_pairs`; wrongness rule: an extracted item is incorrect only if it is not a gold item of its document).

## 1. Scorer check (final per-annotator configuration, `civ_heldout_rand_rules.jsonl` vs `civ_heldout.jsonl`)

| spurious | boundary | omitted | printed (Table 7) | match |
|---|---|---|---|---|
| 24 | 56 | 72 | 24 / 56 / 72 | True |

Rules file equals the validation rule (`vcap`) applied to the raw rand arm at scoring time: **True**

## 2. The 24 spurious items by class

| class | n |
|---|---|
| (a) span variant of same-type gold (containment) | 5 |
| (a) span variant of same-type gold (token overlap) | 4 |
| (b) span variant of other-type gold (containment) | 3 |
| (b) span variant of other-type gold (token overlap) | 1 |
| (c) head/tail of coordination, other part gold | 6 |
| (d) no gold entity overlaps (different concept) | 5 |
| **total** | **24** |

Span variant or coordination part (a+b+c): **19 of 24**; different concept (d): **5**

### Item listing

| doc | annotator | item | type | closest gold | gold type | class | char Jaccard |
|---|---|---|---|---|---|---|---|
| CIV-工业生产监控-013 | qwen2.5-7b | 并发处理不少于100个 | Metric | 支持不少于100个并发 | Metric | a_overlap | 0.6667 |
| CIV-应急救援指挥-013 | qwen2.5-7b | 并发处理不少于1000个 | Metric | 支持不少于1000个并发 | Metric | a_overlap | 0.6667 |
| CIV-民航航班保障-001 | qwen2.5-7b | 该系统 | System | 气象信息融合 | Capability | d_none | 0.0 |
| CIV-民航航班保障-019 | qwen2.5-7b | 关联数据 | Object | 旅客行李数据 | Object | c_coordination | 0.25 |
| CIV-气象服务保障-017 | qwen2.5-7b | 并发处理不少于1000个 | Metric | 支持不少于1000个并发 | Metric | a_overlap | 0.6667 |
| CIV-环境监测预警-010 | qwen2.5-7b | 并发处理不少于1000个 | Metric | 支持不少于1000个并发 | Metric | a_overlap | 0.6667 |
| CIV-民航航班保障-017 | qwen3-8b | 航班计划编 | Capability | 航班计划编排 | Capability | a_containment | 0.8333 |
| CIV-医院信息平台-009 | llama3.1-8b | 相关系统 | Platform | 分诊引导管理 | Capability | d_none | 0.0 |
| CIV-工业生产监控-003 | llama3.1-8b | 关联数据 | Object | 能耗数据 | Object | c_coordination | 0.3333 |
| CIV-工业生产监控-014 | llama3.1-8b | 自动化 | Metric | 产线状态监测 | Capability | d_none | 0.0 |
| CIV-政务服务审批-014 | llama3.1-8b | 相关系统 | Platform | 申请材料核验 | Capability | d_none | 0.0 |
| CIV-民航航班保障-019 | llama3.1-8b | 关联数据 | Object | 旅客行李数据 | Object | c_coordination | 0.25 |
| CIV-环境监测预警-008 | llama3.1-8b | 环境监测预警业务 | Object | 环境监测预警 | Domain | b_containment | 0.75 |
| CIV-环境监测预警-010 | llama3.1-8b | 关联数据 | Object | 监测数据 | Object | c_coordination | 0.3333 |
| CIV-医院信息平台-009 | falcon3-7b | 药品 | Capability | 药品库存监测 | Capability | a_containment | 0.3333 |
| CIV-城市运行管理-009 | falcon3-7b | 运行态势监测过程 | Object | 运行态势监测 | Capability | b_containment | 0.75 |
| CIV-应急救援指挥-013 | falcon3-7b | 救援力 | Capability | 救援力量调度 | Capability | a_containment | 0.5 |
| CIV-智慧农业-013 | falcon3-7b | 关联数据 | Object | 墒情数据 | Object | c_coordination | 0.3333 |
| CIV-智慧农业-013 | falcon3-7b | 全流程管理 | Object | 农机作业管理 | Capability | b_overlap | 0.2222 |
| CIV-民航航班保障-004 | falcon3-7b | 关联数据 | Object | 旅客行李数据 | Object | c_coordination | 0.25 |
| CIV-气象服务保障-003 | falcon3-7b | 任务全程保持在线 | Condition | 气象服务保障 | Domain | d_none | 0.1667 |
| CIV-电信网络运维-009 | falcon3-7b | 城市高楼 | Condition | 城市高楼密集环境 | Condition | a_containment | 0.5 |
| CIV-电网调度-006 | falcon3-7b | 故障隔离处 | Capability | 故障隔离处置 | Capability | a_containment | 0.8333 |
| CIV-轨道交通调度-006 | falcon3-7b | 车辆段 | Object | 车辆段 | Platform | b_containment | 1.0 |

## 3. Validation on the 56 high-consensus non-gold items (Table S27 note)

Reproduced items (>= 3 of 4 annotators, absent from gold, unrevised outputs): **56**; matches the authors' blind-key ctrl set: **True**

| class | n |
|---|---|
| (a) span variant of same-type gold (containment) | 48 |
| (a) span variant of same-type gold (token overlap) | 0 |
| (b) span variant of other-type gold (containment) | 0 |
| (b) span variant of other-type gold (token overlap) | 0 |
| (c) head/tail of coordination, other part gold | 7 |
| (d) no gold entity overlaps (different concept) | 1 |

Containment (same type): 48; containment (any type): 48; coordination: 7. Note expects 48 containment + 8 coordination tails; reproduced: **False**

Type breakdown of the 48 same-type containment items: [('Condition', 5), ('Domain', 33), ('Metric', 7), ('Object', 3)] (note prints Domain 33, Metric 7, Condition 5, Object 3).

Items that are neither containment nor coordination (the discrepancy to the note's 48 + 8 split):

| doc | item | type | n annotators | class | closest gold | gold type | char Jaccard |
|---|---|---|---|---|---|---|---|
| CIV-环境监测预警-008 | 日志 | Object | 3 | d_none | 水质采样管理 | Capability | 0.0 |

