# ND4 / E1 — 判读：HacRED 活门演习（条件 (v) 首次真实运行）

- 运行时间：2026-12-12，按 prereg（sha256 `e7c71631…`）与脚本（sha256 `9f78a208…`）执行
- 结果件：`E1_GATE_RESULT.json`、`E1_TABLE.md`、`run_console.log`
- 总结：**12/12 REJECT；10/12 参照读数本可过 0.85 地板；下界 0.294–0.593，全部远低于 0.85**
- 与预注册预期一致（预注册写明"预期 12/12 REJECT，且多数参照读数过地板"）；无偏离。

## 一、活门判定表（k = 40 篇真实中文文档，HacRED 人工验证金标）

| 臂 | 模型 | 参照读数 | 真实均值 | 真实 SD | 下界 | 判定 |
|---|---|---|---|---|---|---|
| d0 | qwen2.5-7b | 0.919 | 0.552 | 0.273 | 0.480 | REJECT |
| d0 | qwen3-8b | 0.936 | 0.540 | 0.221 | 0.482 | REJECT |
| d0 | llama3.1-8b | 0.908 | 0.534 | 0.259 | 0.465 | REJECT |
| d0 | falcon3-7b | 0.775 | 0.362 | 0.253 | 0.294 | REJECT |
| b6 | qwen2.5-7b | 0.967 | 0.653 | 0.225 | 0.593 | REJECT |
| b6 | qwen3-8b | 0.959 | 0.624 | 0.251 | 0.557 | REJECT |
| b6 | llama3.1-8b | 0.978 | 0.629 | 0.210 | 0.573 | REJECT |
| b6 | falcon3-7b | 0.913 | 0.449 | 0.247 | 0.383 | REJECT |
| rand | qwen2.5-7b | 0.923 | 0.486 | 0.228 | 0.426 | REJECT |
| rand | qwen3-8b | 0.968 | 0.513 | 0.218 | 0.455 | REJECT |
| rand | llama3.1-8b | 0.922 | 0.556 | 0.247 | 0.491 | REJECT |
| rand | falcon3-7b | 0.823 | 0.387 | 0.256 | 0.319 | REJECT |

参照-真实落差（全部 12 对）：**+0.315 ～ +0.464**。参照读数过 0.85 的 10 对，其真实均值只有 0.449–0.653。

## 二、失败解剖（按 S7.3 格式，归因到命名的缺陷）

1. **缺陷 = 参照分布与目标真实分布不一致**（不是门"失灵"）：参照读数系统性高估真实准确率 0.32–0.46；门按设计扣留全部证书。这正是条件 (v) 存在的理由，本次以真实谓词在真实文档上再现。
2. **逐文档异质性高**（真实 SD 0.21–0.27）：40 篇样本下单侧下界比均值低 0.06–0.09，门的保守性与 OC 表一致。
3. **b6 臂（手写示例）优于 d0**（如 qwen2.5：0.653 vs 0.552），但离 0.85 仍差 0.26+；**rand 臂（金标示例）在 HacRED 上不升反降**（0.486–0.556 vs d0 的 0.53–0.55 量级，qwen2.5 明显下降 0.552→0.486）——与论文"演示跨语言迁移有代价"的判断一致，且在中文真实文本上**修复不足以过门**。
4. **与仿真版的关系**：论文 Table 8 的"Ten readings would pass; the gate withholds all"是仿真抽样；本记录用**同一评分定义**在**全部 40 篇真实文档**上以**真实谓词**逐配置复现了该结论（10/12 参照过地板，12/12 门拒绝）。仿真结论在活体上成立。

## 三、对评审 R1/F1 的覆盖

- S3-W2（"无真实亚洲语言文档通过过活门"）：本记录是**第一次真实运行**。判定为拒绝，且拒绝被归因到命名缺陷（参照高估，非门崩溃）；按 S3 的"pass or fail 均可发表"标准，此项证据成立。
- S1-W2（显著性缺口）：提供"门在中文真实文本上的活体行为"记录；**不**声称"中文部署已成功"——修复路径（金标无关）在 HacRED 上仍不成立，这与论文既有结论一致，写入时不得过度表述。
- S5-C1（验证不对称）：活体记录证实"真文本上构造环未闭合"，同时给出条件 (v) 的活体工作证据（门确实扣留）；C1 的框架层修法仍按写作方案执行。

## 四、入稿建议（供 W7 使用）

新小节（建议 §5.4 末或 §5.5 前）一段 + 一张小表（可压成两句 + 表中的 4 个代表行，全 12 行放补充材料）：
> "Run live, the condition-(v) gate on the 40 HacRED documents rejects all twelve configurations (lower bounds 0.29–0.59 against the 0.85 floor), while ten of their reference readings clear the floor: the calibration gate withholds certificates the reference readings would have granted, now computed on the actual documents rather than simulated. The rejection is traced to the reference distribution overstating real accuracy by 0.32–0.46, not to a gate failure. The hand-written-example repair raises real accuracy over the definitions-only arm on all four models (0.653/0.624/0.629/0.449 vs 0.552/0.540/0.534/0.362) but keeps every configuration far below the floor; the gold-demonstration arm raises it on two of four models and lowers it on the other two."
（数字均由 E1_GATE_RESULT.json 打印，措辞按实；正式入稿时以脚本重印为准。）

## 五、偏离记录

无。干跑仅用于核类型方案（2 篇 × 12 组合），未产生门判定；全量结果与预注册预期一致。
