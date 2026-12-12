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