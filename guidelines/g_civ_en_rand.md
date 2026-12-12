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

## 6. Annotation Examples (complete documents; demonstrate what should not be extracted and phrase boundaries)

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
