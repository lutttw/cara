# 稳定性条款评估 — 偏离记录（R18 / A1′）

预注册：`STABILITY_PREREG.md`（SHA-256 `4cc12b45962412c1717ef22b394f5ae974b80c7f5f3d0e3fcef7e8e1c5f7ebf6`，计算之前落盘，之后未改）。
本文件记录评估脚本与输出记录相对预注册的偏离。三项偏离都在发布之前（2026-12-08）发现并处理；**读数本身（边际、标准误、|边际|/SE、逐行稳定性标注）两版记录逐项相同**（311 个字段逐一比对，0 处不同）。

## D1　V18 的 strict 标准误取法

- 预注册 §3 写的是：strict 的 SE “由逐文档读数算，n=50”。
- 实际主读数：取 `runs/V18/V18_OPERANDS.json` 已记录的文档级 bootstrap 95% 区间，SE = (hi − lo) / (2 × 1.959964)，记录里标 `se_ii_derived` 并写明来源。没有重新抽样，因为预注册没有为 V18 登记重抽的 B 与种子，重抽会引入未登记的参数。
- 敏感性读数：另给逐文档 SD/√n（SD 取自 `runs/r18/V18_POOLED.json`，n=50），记录里标 `ratio_ii_per_document`。两种取法下 8 行的稳定性判定相同：
  - 批次 A：未修复 23.5 / 23.9，最终配置 44.6 / 43.4，可部署（融合）54.1 / 55.7，未修复融合 4.3 / 4.3；
  - 批次 B：未修复 19.9 / 20.0，最终配置 26.7 / 26.9，可部署（融合）34.2 / 35.0，未修复融合 4.4 / 4.4。

## D2　首版记录缺“原判定 / withheld”字段（预注册 §4）

- 首版：脚本 SHA-256 `d79d6800a6f0a1db390137752b8926567e30578698d08705c53dc121ef696b06`（留档 `stability_eval_v1.py.txt`，2026-12-08 13:05 运行），输出 SHA-256 `6860b502a63090c649930fc5417d6958e281703dccf8db5ca4f48770794b3431`（留档 `STABILITY_first_run.json`）。
  - 选择集各行 `verdict_revised` 为 null；E9 各行没有原判定，也没有 withheld 标注；
  - 汇总缺“被 withhold 的证书数”与“三份已发证书各自的 |边际|/SE”；
  - V18 臂名沿用操作数记录的内部键名（`final` / `final_rule` / `fused`），其中 `final_rule` 实为可部署融合臂、`fused` 实为未修复融合臂，容易被误读。
- 第 2 版（2026-12-08，发布前）：按预注册 §4 补齐——
  - 原判定：选择集取 `runs/CONCORD/CIV_ACCEPTANCE.json` 的 `pass_revised`；E9 取 `runs/E9/E9_VERDICT.json` 的 `prospective`；V18 取 `cmp_R_vs_U` / `cmp_F_r_vs_F_u` 的 `all_pass`，未修复臂按地板判；run 11 取 `V17_VERDICT.json`。
  - 叠加规则：原判定为 reject 的行保持 reject；原判定为 CERTIFY 且 sample-dependent 的行记 `withheld`。
  - 汇总补 `withheld`、`verdicts_changed`、`withheld_total` 与 `issued_certificates`。
  - V18 臂名改为显式名：`unrevised` / `final_configuration` / `deployable_fused` / `unrevised_fused`。
- 结果：E9 上两条（`handwritten`、`handwritten_rule`）由 CERTIFY 记为 withheld；`opro` 行保持 reject；选择集与 V18 无判定变化；三份已发证书的比值为 44.646、54.149、7.235，均大于 2。
- 第 2 版脚本另把默认的发布包根路径由本地目录改为仓库根目录（`stability_eval.py` 位于 `<仓库根>/runs/r18/`，在发布包内不设环境变量即可运行）；记录由第 2 版脚本重生成，读数与首版留档逐项相同（比对 311 个字段，0 处不同）。

## D3　E9 未修复行的 η 操作数

- `runs/E9/E9_OPERANDS.json` 的 `d0` 行在 `borderline.margins.i_eta` 记 0.5、`borderline.se.i_eta` 记 0.0：未修复臂没有残差比，这是操作数记录里的占位值。
- 评估不把这个占位值当作可评操作数：记 `evaluated: false` 并写明原因，不计入该行最小比值。`d0` 行的最小比值因此取自 strict（22.0）与 guard（5.5）。
- 同理，`deployable` 行的 `iv_guard` 没有标准误，不计入；该行最小比值取自 η 与 strict（30.6）。
- 首版记录对这两处的处理相同（只是没有写明原因）。

## 没有偏离的部分

- 条款文本、k = 2、评估范围（选择集 14 臂、E9 14 臂、V18 两批、run 11 门）与预注册 §2–§3 一致。
- 没有自助标准误的操作数（(iii′) 的计数差、V18 的 η 与 guard、run 11 之外的实金标筛查运行）不评估，也不当作通过；稿内 §S8.16 写明评估覆盖了哪些操作数。
