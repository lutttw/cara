# V17 勘误 1 —— 盲审脚本的门区分支索引错误

**时间**：2026-12-05 15:48:25。**性质**：冻结件的辅助脚本缺陷；不涉及证书统计量、门槛、k、任何预测文件或被哈希的文件。

## 发生了什么
- 15:47:11 门区阶段在盲审步骤中止：`v16_stepzero.py --scope gate` 抛出 `ValueError: too many values to unpack (expected 2, got 4)`。原因：门区分支把封存记录字典（键为 gold / sent_tokens / sent_tags）当成金标列表遍历，应为 `g['gold']`。
- 中止发生在任何评审调用之前：没有评审读到金标；`v17_stepzero_gate_*` 输出文件不存在。访问日志在 15:47:11 留有一行 `purpose=blind-audit-gold`（脚本先写日志、后构建条目），该次访问未产生任何读数。
- 四个臂的预测已在 15:47:11 完成并冻结于 `V17_gate_manifest.json`，不受影响。

## 处置
- **不修改任何被 `V17_FROZEN_SPEC.json` 哈希的文件**（生成副本时已核对全部 21 个哈希一致）。
- 生成 `v16_stepzero_fixed.py`：与冻结脚本逐行相同，仅下列一行不同。盲审由该副本执行，输出文件名与清单所期望的相同。
- 盲审结果不进入任何判决操作数：两位评审都否决的金标条目只用于透明项（剔除后的 filtered 读数）与审计记录。

## 差异（唯一一处）
```diff
--- v16_stepzero.py (frozen)
+++ v16_stepzero_fixed.py
@@ -52,3 +52,3 @@
         f.write(f'{now()} ACCESS split=gate purpose=blind-audit-gold (two judges of other lineages; predictions frozen; no scoring)\n')
-    arts = [(s, texts[s], [list(x) for x in ordered_items([tuple(y) for y in g])]) for s, g in sealed.items() if s in texts]
+    arts = [(s, texts[s], [list(x) for x in ordered_items([tuple(y) for y in g['gold']])]) for s, g in sealed.items() if s in texts]
     arts.sort(key=lambda x: x[0])                      # 编号顺序 = 按文章 sha 排序后的保序去重条目，与门评分器一致
```

## 哈希
- `v16_stepzero.py`（冻结，未改动）：`ba92a7aa61306311c372fab368d1ef4063f0451af1f9827f52f464498c349d06`
- `v16_stepzero_fixed.py`（执行盲审的副本）：`deb022538a5452d70f50dfc6903061ffc60e4e4697f4f82cd473aa0f605adb7d`

## 访问日志中的 blind-audit-gold 行
```
2026-12-05T15:47:11 ACCESS split=gate purpose=blind-audit-gold (two judges of other lineages; predictions frozen; no scoring)
```
第一行为中止的那次；其后为副本执行时的记录。
