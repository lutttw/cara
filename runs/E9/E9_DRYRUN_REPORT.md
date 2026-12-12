# E9 CPU 干跑报告（预注册审定之前；无 GPU、无模型推理、无真实标注）

- 时间：2026-12-06（修订版：处理作者决定已录入预注册；去重集合按确认改为 CONCORD 280 + V18 280 = 560 篇后重跑全部干跑项）；解释器：本机 Python 环境的 `python.exe`（3.13.13，`-I` 隔离模式）
- 范围声明：本报告的全部证据来自 **`E9_matrix_fresh\_dryrun\` 暂存目录** 的 CPU-only 干跑。**正式生成从未在实验根目录运行**（实验根目录目前只有：预注册草稿、管线、启动器、约定陈述书草稿、访问日志与本报告）；**没有任何内容被正式哈希封存**（干跑冻结规格带 `dry_spec=true`、`signed=false` 标记，真实 `smoke`/`annotate`/`evaluate` 会拒绝干跑规格）；**没有调用 GPU、没有加载任何模型**（`torch`/`transformers` 仅在 `smoke`/`annotate` 的推理函数内惰性导入，干跑全程未触发）。

## 1. 评分路径验证：在 V18 发布输出上复现 V18 印刷操作数（`selftest-v18`）

- 输入（只读）：V18 批 A 的发布标注输出与金标（`v18_A.jsonl` / `v18_A_U.jsonl` / `v18_A_R.jsonl`）；对表目标为发布件 `runs/V18/V18_OPERANDS.json` 批 A 全部字段。
- 结果：**112 项逐项对表，0 不一致（0.6 s）**——覆盖 U/R/F_u/F_r/F_r_vcap_first 五臂的 strict/lo/hi/loose/spur/bd/miss/dev/per_annotation/cap_*/ρ/ρ_incl/guard/cut/n_ann/rel、两组比较的 (i)/(ii)/(iv)/区间与 10,000 次配对自助（含 `excludes_zero`）、H3 两目标的差均值与等价判定、截断与解析失败计数。证据：`_dryrun\selftest_v18_result.json`。
- 含义：评分路径（解析 → 匹配 → 文档 F1 → 自助 → 融合 → vcap → 判据）与 V18 冻结实现逐位一致，无 GPU 即可验证。

## 2. 生成器与去重（`generate --scratch`，种子 20261208）

- 生成器副本 `gen_e9.py` 机械生成，断言恰好 4 行差异（种子 20261129→20261208、输出目录、报告路径、词表根）；子进程 CPU 运行成功，280 篇（14 域 × 20）+ 全金标。
- **去重**（已确认的去重集合：CONCORD 语料 280 篇 + V18 运行全部 280 篇 = **560 篇**）：
  - **精确重复：0 篇**（句集相等口径，对 560 篇已见文档）；
  - **最大句级 Jaccard = 0.364，中位 0.161**（p90 0.222；≥0.5 的为 0 篇 → 无预警）。证据：`_dryrun\e9_dedupe_report.json`。
- **批构建**：V18 批 A 规则（14 域 k∈{1,2,3} + 第 1–8 域 k=4）→ **50 篇**，14 域全覆盖、含金标（904 个金标实体），批 SHA-256 `8fddae4fe1e0768f4b32c54ee8390e9e47f149566101a4857aaccb7c6dde94a9`；其余 230 篇未用。证据：`_dryrun\e9_batch.jsonl`、`_dryrun\E9_BATCH_MANIFEST.json`。
- **确定性**：修订后连续三次 `generate --scratch` 的 `e9_docs_all.jsonl` **逐字节一致**（SHA-256 `25f15923bfbabdc27c0b270133819fee2a0338f5fca2e38c93d819bee9af6f50`）——正式 `generate`（预注册封存后运行）将复现同一批文件，管线内置与干跑件的逐字节一致性复核。

## 3. 断点续跑记账（`dry-annotate`）

- 7 个配置各写 200 行确定性假标注：先写半文件（100 行）→ 记账 `done=100, pending=100` → 补全 → `done=200, pending=0`，**7/7 配置断言通过**。证据：`_dryrun\dry_annotate_report.json` 与各 `_dryrun\e9_ann_<键>.jsonl`（假数据，永不进读数）。

## 4. 评估代码全流程（`evaluate --dry`，约 4 s CPU）：回溯锚复现表 S20

回溯锚（同一套评分函数在存档选择集标注上重算；配置→指南映射 = 公开发布 `guidelines/` 的文件）**14/14 行复现表 S20 印刷值，14/14 行判定复现 "revised" 列**——配置→指南映射由此得到数据验证：

| 表 S20 行 | 指南 | 重算 strict | 表 S20 | 判定复现 |
|---|---|---|---|---|
| Unrevised (D0) | g_b0.md | 0.6159 | 0.616 | reject ✓ |
| Gold demonstrations | g_civ_rand.md | 0.9639 | 0.964 | CERTIFY ✓ |
| Gold demonstrations + rule（final） | vcap(rand) | **0.9654** | 0.965 | CERTIFY ✓（= V18 H3 的选择集目标 0.9654） |
| Hand-written examples | g_b6.md | 0.8404 | 0.840 | reject ✓ |
| Hand-written + rule | vcap(b6) | 0.8448 | 0.845 | reject ✓ |
| Bootstrap-selected outputs | g_civ_boot.md | 0.9108 | 0.911 | CERTIFY ✓ |
| Bootstrap + rule | vcap(boot) | 0.9210 | 0.921 | CERTIFY ✓ |
| Gold demos (minimum overlap) | g_civ_zo.md | 0.9359 | 0.936 | CERTIFY ✓ |
| Min-overlap + rule | vcap(zo) | 0.9404 | 0.940 | CERTIFY ✓ |
| Iterated specification | g_civ_opro_auto.md | 0.3752 | 0.375 | reject ✓ |
| Iterated spec + rule | vcap(opro) | 0.3917 | 0.392 | reject ✓ |
| Specification + demonstrations | g_civ_opro_rand.md | 0.0225 | 0.022 | reject ✓ |
| Spec + demos + rule | vcap(opro_rand) | 0.0243 | 0.024 | reject ✓ |
| Deployable (fused) | MV(rand, τ=0.3) | 0.9832 | 0.983 | CERTIFY ✓（= V18 复现门核对的 deployable 值 0.9832） |

- 勘误记录：修订前的第一次 `evaluate --dry` 曾在唯一一个浮点边界上触发回溯锚失败（opro_rand 重算 0.0225 vs 印刷 0.022，差恰为 0.0005 的二进制表示误差）；容差比较已修正为"舍入到 3 位相等 或 差 ≤ 0.0005 + 1e-9"，此后全部复跑 14/14 通过（含本次修订后重跑）。
- **borderline 机制（在真实回溯数据上固化）**：`handwritten_rule` borderline（strict 边际 0.0052 < SE 0.00702）；`opro` borderline（guard 边际 0.1192 < SE 0.16983）；其余 12 行非 borderline（逐行边际与 SE 见 `_dryrun\E9_OPERANDS_DRYRUN.json`）。与论文表 S46 的敏感性图景一致（规范臂整体不敏感、hand-written 族贴近 0.85 地板）。
- **H1/H2/H3 代码路径**（假标注，无读数效力）：假噪声在 bootstrap/deployable 两行造出非 borderline 翻转 → H1 正确输出 NOT-SUPPORTED 并列出行名；Spearman ρ=1.0（H2 路径）；H3 配对自助给出区间与含零判定；截断/解析计数正常；(v) 记不适用。证据：`_dryrun\E9_OPERANDS_DRYRUN.json`、`_dryrun\E9_VERDICT_DRYRUN.json`。

## 5. 提示词组装（7 个需标注配置，CPU，无模型）

`_dryrun\check_prompts.py`：每配置指南文件可读、**SHA-256 与干跑冻结规格一致**、system（指南）+ user（50 篇批首篇，277 字符）可组装且不含金标字段；compact 行样例解析正确。修订后复跑 **7/7 PASS**。证据：`_dryrun\prompts_check.json`。

## 6. 冻结路径与启动器

- `freeze --allow-unsigned --scratch`（修订后重跑）：干跑规格写入 `_dryrun\E9_FROZEN_SPEC.json`（预注册哈希、生成器源/副本、docs_all/去重报告/批件、7 份指南、4 个模型快照目录名、`scoring/` 发布评分件、条件文本整文件+规范文本双哈希（规范哈希 = 文件内嵌 `7ae21c80f0b8e1e0…`，断言通过）、回溯锚数据件、解码参数、判据、假设与 borderline 定义、三组种子）；`dry_spec=true`、`signed=false`——真实子命令会拒绝。
- `e9_launch_when_gpu_free.py` 编译通过；轮询/白名单/连续 10 分钟判定/冒烟→正式→评估序列/重试 ≤3/全程追加 `E9_RUN_LOG.txt` 的逻辑就位，未被运行。

## 7. 未做之事（红线复核）

- 未运行 `generate`（正式模式）、`smoke`、`annotate`、真实 `evaluate`、真实 `freeze`；实验根目录无正式运行产物。
- 未加载任何模型、未触发 `torch`/`transformers` 导入、未触碰任何进程（干跑也未查询 `nvidia-smi`）。
- 未执行或 import 任何在位项目脚本（全部函数文本拷贝；验证规则源仅按字面正则解析 `WL_CIV`）。
- 访问日志 `E9_ACCESS_LOG.txt` 记录了全部干跑调用（CPU），可供处理作者复核。
