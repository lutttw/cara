# 筛查协议修订 #1（2026-12-03，探针#1 评分之后、配方探针#2 之前落盘）

## 背景
零样本探针（dev-0 idx 0-9，GLM-4.6 T=0，码本=README+逗号补丁）篇均 0.70 < 0.93，按原判据 = NO-GO。
错误解剖（probe_kleister_result.json，12 错）：
- jurisdiction ×5：模型照抄 "STATE_OF_X / COMMONWEALTH_OF_X"，金标约定 = 光杆州名（README 未载）。
- party ×5：金标 Canonical 化约定未载于码本——去括注描述 "(AN ELECTRIC MEMBERSHIP CORPORATION)"、去引注 "(EMPLOYEE)"、后缀归一（Incorporated→Inc.）、去冠词（The_Stilwell_Group→Stilwell_Group）、疑似去先导词（First_Financial_Northwest→Financial_Northwest；待 DEV 核实）、单复数（Technologies→Technology，疑似以签名块形态为准；待 DEV 核实）。
- 真阅读错误 ×1：doc8 effective_date 欠填（金标 2008-03-31，模型空）。
- 证据查找本身零失败：jurisdiction/party 的证据全部命中正确文本位置，仅值形态不合约定。

## 判定
阅读层（找证据）在零样本下已近满分；失败层是值规范化约定 = 五域链 L3/L4 的已知可治愈形态（DEV 取值表 + 约定规则）。
原判据"零样本 ≥ 0.93"量的是读者层+约定层之和，对约定密集域失真 → 修订：GO 判据移至**配方探针**。

## 修订内容（即刻生效，先于探针#2）
1. 配方探针 = 阅读层零样本（同#1提示词骨架）+ 约定层规则，规则**只**从 train 头部 DEV 文档金标挖掘（机械规则：jurisdiction 取值表=DEV 金标州名表，"State of/Commonwealth of X"→X；party 规则=去括注/去引注/去冠词 The/后缀按 DEV 词表归一/逗号去除；其他键按 DEV 直方图封口）。规则文件在探针#2 前落盘并 sha256 记录。
2. 探针#2 文档 = dev-0 idx 10-19（与#1 不相交，均未见过金标）。探针#1 的 10 篇结果封存，不进任何规则。
3. GO 判据 = 配方探针篇均严格键正确率 ≥ 0.93（同前）；零样本层 0.70 记录在案，不重跑、不换集。
4. 失败模式预告：若#2 仍 < 0.93 且错误仍为约定类 → 该域判"约定层治愈成本过高"降级；若为阅读类 → 数据集降级换 CUAD。
5. burn 台账：dev-0 idx 0-9（探针#1）+ idx 10-19（探针#2）+ 全 83 篇盲审（S2/S3）→ v12 门只从 train 尾部出。
