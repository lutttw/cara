# 稳定性条款评估 — 分析预注册（R18 / A1′）

落盘时间：2026-12-08（计算之前）。本文件 sha256 落盘为 `STABILITY_PREREG.sha256`；评估脚本 `stability_eval.py` 须带 `--prereg-sha` 核对。冻结后不改；偏离写 `STABILITY_DEVIATIONS.md`。

## 1. 背景

第十八轮评审（魔鬼代言人席 M2、方法学席 W7）指出：验收条件集没有"边际对自助标准误"的稳定性条款；E9 预注册复评里一条非边界判定在离地板约 1.4 个自助标准误处翻转。
本分析把一条稳定性条款写成协议条款（正文条件 (vi)），并在**全部已发布的操作数**上评估它。这是对冻结条件集的**事后修订**：条款标注加入日期（2026-12-08），在 §S6.1 的带日期更正清单登记，并明确它不改变任何已发证书。

## 2. 条款（冻结文本）

> **(vi) Stability.** A verdict is issued only where every acceptance operand's margin to its threshold exceeds twice that operand's bootstrap standard error; within that band the verdict is recorded as sample-dependent and no certificate is issued.

- k = 2。与 E9 预注册的 borderline 定义（边际小于 1 倍自助标准误）同向、更严。
- "every acceptance operand" = 条件 (i) η、(ii) strict、(iii′) 单调条件、(iv) guard、(v) 校准门——凡记录里带自助标准误的操作数。

## 3. 评估范围与数据（冻结；只用已发布操作数，零 GPU、零新标注）

| 样本 | 记录 | 操作数（有 SE 的） |
|---|---|---|
| 选择集，14 臂（Table 10 / S20） | `runs/r16/A1_SELECTION_SE.json` | 条件 (ii)：strict 对 0.85 地板的边际 / 自助 SE（B=2000，种子 20261208） |
| E9 批次，14 臂（Table S52） | `runs/E9/E9_OPERANDS.json` 各行 `borderline.margins` 与 `borderline.se` | η、strict、guard 三个操作数（B=10000，种子 20261206） |
| V18 批次 A、B（Table S48） | `runs/V18/V18_OPERANDS.json` | strict（SE 由逐文档读数算，n=50）；其余操作数无 SE——只评 strict |
| run 11 真实文本门（Table 9） | `runs/real_gold/screening/V17_VERDICT.json` | 条件 (v) 的门读数（SE = SD/√k，k=100） |

**没有自助 SE 的操作数不评估、也不假装通过**：记录里标 `not_evaluated`，正文写明评估覆盖的是哪些操作数。
(iii′) 单调条件的操作数是计数差，无 SE：不评估。

## 4. 读数（冻结）

每行输出：样本、臂、每个可评操作数的 {读数, 阈值, 边际, SE, |边际|/SE}；该行的稳定性判定：
- 所有可评操作数 |边际|/SE > 2 → `stable`；
- 任一可评操作数 |边际|/SE ≤ 2 → `sample_dependent`；
- 再叠加原判定：原判定为 reject 的行，稳定性标注不改变 reject；原判定为 CERTIFY 且 sample_dependent 的行，在条款 (vi) 下**不发证书**（记 `withheld`）。

汇总：各样本 stable / sample_dependent 的行数；被 withhold 的证书数；三份已发证书（V18 批次 A 最终配置、V18 批次 A 可部署配置、run 11）各自的 |边际|/SE。

## 5. 预期（落盘时据已看过的数如实写；不是判定依据）

处理编辑备料时已看过 A1 与 E9 的操作数：选择集上两条 hand-written 行落入（1.48、0.70）；E9 上除这两行（strict 1.44、0.74）外，"Iterated specification" 行的 guard 操作数为 0.70——该行本就是 E9 预注册 borderline 列标 yes 的两行之一。V18 两批与 run 11 的证书行预期 > 2。**本分析不预判其它结果**；若出现未预料的行落入，如实入记录与正文。

## 6. 不确立什么

条款对新数据的前瞻效力；它在这里只是对已发布操作数的事后评估。
