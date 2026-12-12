# 软件需求文档 · 能力项标注指南（C1-Pilot 版 v1.0）



## 1. 任务

从需求文档中抽取**能力项实体**及其关系，按行格式输出。



## 2. 实体类型定义

| 类型 | 定义 |

|---|---|

| Capability | 系统应具备/支持/实现/提供的能力 |

| Object | 能力作用的数据或目标 |

| Platform | 执行能力的平台单元/载体 |

| Metric | 性能指标要求（时延、准确率、容量、精度等） |

| Condition | 环境或触发条件 |

| Domain | 任务域 |



## 3. 关系类型

applies-to（适用于）、acts-on（作用于）、performed-by（由…执行）、constrained-by（受约束于）、part-of（包含于）。



## 4. 输出格式（每行一条记录，先全部实体行，再全部关系行；不要解释，不要输出其他内容）
实体行：E|类型|文本
关系行：R|头实体|尾实体|关系类型

示例：
E|Capability|某项功能能力
E|Object|某类数据
R|某项功能能力|某类数据|acts-on

要求：
- 文本摘录原文中的短语，保持原文用词
- 只输出文档中明确出现的实体；不要发明文档中不存在的短语
- 关系中的头实体/尾实体必须与某个实体行的文本完全一致

## 5. 标注流程
逐句阅读全文 → 识别实体 → 识别实体间关系 → 按 §4 输出。


## 6. 标注示例（英文文档，来自同族英文生成器；类型体系与约定相同，示范短语的边界与数值指标的表达）

Example 1 (training document SYNTHEN-airport_ground_ops-010, constructive gold):
Document:
[1] The system shall provide ramp safety monitoring capability, enabling unified processing of delay records and stand assignments.
[2] This capability shall be operated by the gate assignment server, which shall remain online throughout the mission.
[3] The aforementioned capability shall satisfy a processing latency of no more than 800 ms as well as an accuracy of no less than 98%.
[4] Under limited bandwidth conditions, this capability shall support at least 500 concurrent processing tasks.
[5] The system shall further support turnaround progress tracking, providing unified handling of vehicle position feeds within a common data framework.
[6] The system shall also provide a ground vehicle routing capability for automated handling of baggage scans.
[7] The system shall be equipped with stand allocation management capability, covering the collection, processing, and distribution of weather advisories and turnaround checklists.
[8] This capability shall rely on ground vehicle trackers and shall be monitored centrally.
[9] In terms of performance, this capability shall achieve an accuracy of no less than 95%, together with a localization error of no more than 50 m.
[10] Whenever a security alert occurs, this capability shall complete degraded switchover with a switchover time of no more than 2 s.
[11] The system shall further support slot compliance checking, providing unified handling of flight schedules within a common data framework.
[12] Separately, periodic reviews of delay records shall follow the standing quality assurance procedure.
[13] The capabilities described above shall be applied to airport ground ops scenarios and shall support coordinated execution.
[14] The system shall keep complete execution logs for the aforementioned capabilities to support after-action review.
Correct output:
E|Capability|ramp safety monitoring
E|Object|delay records
E|Object|stand assignments
E|Platform|the gate assignment server
E|Metric|a processing latency of no more than 800 ms
E|Metric|an accuracy of no less than 98%
E|Condition|limited bandwidth
E|Metric|support at least 500 concurrent processing tasks
E|Capability|turnaround progress tracking
E|Object|vehicle position feeds
E|Capability|ground vehicle routing
E|Object|baggage scans
E|Capability|stand allocation management
E|Object|weather advisories
E|Object|turnaround checklists
E|Platform|ground vehicle trackers
E|Metric|an accuracy of no less than 95%
E|Metric|a localization error of no more than 50 m
E|Condition|a security alert
E|Metric|a switchover time of no more than 2 s
E|Capability|slot compliance checking
E|Object|flight schedules
E|Domain|airport ground ops

Example 2 (training document SYNTHEN-power_grid_monitoring-044, constructive gold):
Document:
[1] The system shall provide demand forecast reconciliation capability, enabling unified processing of switching orders and meter readings.
[2] The aforementioned capability shall be deployed on substation remote terminals, which shall carry out the processing workload.
[3] demand forecast reconciliation shall achieve a throughput of no less than 5000 records per second, together with a throughput of no less than 1000 records per second.
[4] In addition, the system shall implement a voltage stability supervision feature covering load forecasts and its associated data.
[5] Furthermore, documentation related to switching orders shall be maintained for audit purposes.
[6] This group of capabilities primarily targets power grid monitoring operations and shall run in coordination with related systems.
[7] The system shall keep complete execution logs for the aforementioned capabilities to support after-action review.
Correct output:
E|Capability|demand forecast reconciliation
E|Object|switching orders
E|Object|meter readings
E|Platform|substation remote terminals
E|Metric|a throughput of no less than 5000 records per second
E|Metric|a throughput of no less than 1000 records per second
E|Capability|voltage stability supervision
E|Object|load forecasts
E|Domain|power grid monitoring
