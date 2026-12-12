# Software Requirements Document · Capability Annotation Guideline (CIV-EN v1.0)

## 1. Task
Extract **capability entities** and their relations from the requirement document, output line by line.

## 2. Entity Type Definitions
| Type | Definition |
|---|---|
| Capability | An ability the system shall provide, support, implement, or possess |
| Object | The data or target on which a capability acts |
| Platform | The unit or carrier that executes a capability |
| Metric | A performance requirement (latency, accuracy, capacity, precision, etc.) |
| Condition | An environmental or triggering condition |
| Domain | The task domain |

## 3. Relation Types
applies-to, acts-on, performed-by, constrained-by, part-of.

## 4. Output Format (one record per line; all entity lines first, then all relation lines; no explanation, no other content)
Entity line: E|Type|Text
Relation line: R|Head|Tail|Relation type

Example:
E|Capability|some capability name
E|Object|some data item
R|some capability name|some data item|acts-on

Requirements:
- Entity text must be a verbatim phrase from the document, preserving original wording
- Only output entities explicitly present in the document; do not invent phrases
- Relation head/tail must exactly match an entity line's text

## 5. Annotation Process
Read sentence by sentence → identify entities → identify relations between entities → output per §4.

## 6. Annotation examples (Chinese documents from the sibling Chinese generator; same type system and conventions; note phrase boundaries and how metric requirements are expressed)

示例1（训练文档 CIV-医院信息平台-013，构造金标）：
文档：
[1] 系统应具备电子病历质控能力，覆盖药品目录和医保结算单的采集、处理与分发。
[2] 该能力的运行依托医院数据中心完成，并接受统一监控。
[3] 电子病历质控的处理容量不低于1000条/秒，处理时延不超过300毫秒。
[4] 同时系统应实现分诊引导管理功能，覆盖号源数据及其关联数据。
[5] 与此同时，系统需具备手术排程优化功能，对电子病历进行关联分析。
[6] 系统应具备检查报告审核能力，覆盖检验报告和药品目录的采集、处理与分发。
[7] 该能力的运行依托区域卫生平台完成，并接受统一监控。
[8] 检查报告审核的响应时间不超过3秒，准确率不低于95%。
[9] 与此同时，系统需具备号源池调度功能，对药品目录进行关联分析。
[10] 上述各项能力应用于医院信息平台业务场景，并支撑相关业务协同实施。
[11] 该系统需对前述能力的执行过程留存完整日志，以支撑事后分析。
正确输出：
E|Capability|电子病历质控
E|Object|药品目录
E|Object|医保结算单
E|Platform|医院数据中心
E|Metric|处理容量不低于1000条/秒
E|Metric|处理时延不超过300毫秒
E|Capability|分诊引导管理
E|Object|号源数据
E|Capability|手术排程优化
E|Object|电子病历
E|Capability|检查报告审核
E|Object|检验报告
E|Platform|区域卫生平台
E|Metric|响应时间不超过3秒
E|Metric|准确率不低于95%
E|Capability|号源池调度
E|Domain|医院信息平台

示例2（训练文档 CIV-民航航班保障-020，构造金标）：
文档：
[1] 系统应具备航班计划编排能力，覆盖航班动态和旅客行李数据的采集、处理与分发。
[2] 该能力的运行依托登机桥完成，并接受统一监控。
[3] 航班计划编排的响应时间不超过1秒，数据更新周期不超过1秒。
[4] 当定位服务不可用时，该能力应完成降级切换，切换时间不超过1秒。
[5] 同时系统应实现延误原因分析功能，覆盖气象通报及其关联数据。
[6] 系统应提供航班动态监控能力，实现对保障任务单与机位资源的统一处理与管理。
[7] 该能力由机场运行指挥中心负责执行，机场运行指挥中心应在任务全程保持在线。
[8] 上述能力应满足数据更新周期不超过1秒、定位误差不超过5米的要求。
[9] 在高并发峰值环境条件下，该能力应连续稳定运行不少于24小时。
[10] 系统应支持货舱装载管理，对航班动态进行统一处理并纳入同一数据体系。
[11] 与此同时，系统需具备气象信息融合功能，对保障任务单进行关联分析。
[12] 上述各项能力应用于民航航班保障业务场景，并支撑相关业务协同实施。
[13] 系统应对上述各项能力的运行状态进行统一监控与全程记录。
正确输出：
E|Capability|航班计划编排
E|Object|航班动态
E|Object|旅客行李数据
E|Platform|登机桥
E|Metric|响应时间不超过1秒
E|Metric|数据更新周期不超过1秒
E|Condition|定位服务不可用
E|Metric|切换时间不超过1秒
E|Capability|延误原因分析
E|Object|气象通报
E|Capability|航班动态监控
E|Object|保障任务单
E|Object|机位资源
E|Platform|机场运行指挥中心
E|Metric|定位误差不超过5米
E|Condition|高并发峰值环境
E|Metric|连续稳定运行不少于24小时
E|Capability|货舱装载管理
E|Capability|气象信息融合
E|Domain|民航航班保障
