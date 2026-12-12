# 数据集筛查终报 — Kleister-NDA（2026-12-03）

## 判决：GO（按 SCREENING_AMENDMENT_3.md 判据）

探针 #3（dev-0 idx 20-29 全新 10 篇，GLM-4.6 T=0 thinking=disabled，规则 sha 见 probe3_kleister_result.json）：
- **范围 3 键（effective_date/jurisdiction/term）篇均 = 1.0000 ≥ 0.93 → GO**
- 全 4 键（含 party）= 1.0000（透明项，本轮 party 零错）

三轮轨迹（三个不相交文档集，各 10 篇）：
| 轮 | 文档 | 配置 | 范围分 | 全 4 键 | 错误解剖 |
|---|---|---|---|---|---|
| #1 零样本 | idx 0-9 | README 码本+逗号补丁 | — | 0.700 | 11/12 错=约定缺口（州前缀×5、party Canonical 化×5），真读错×1 |
| #2 约定 v1 | idx 10-19 | + DEV-22 约定规则 | — | 0.875 | 机械伪影×3（L.L.C./TESARO._/双下划线）+ decoy 过填×1 + term 歧义×1 |
| #3 约定 v2+示范 | idx 20-29 | + 后缀查表 + train[18] 示范 | **1.000** | 1.000 | 无 |

## 筛查测试项终态
- S1 完整性：dev-0 83 篇零空金标、零格式违规 ✓
- S2 盲态审计：61 个 decoy 抽查 14 个全部正当缺席（空白线/他义务时长/无印出日期）——"无值"语义客观 ✓
- S3 逐字命中：jurisdiction 100%、party 主名 97.5%、date/term 为码本内转换值 ✓
- G1 一致性：κ=0.971（100 篇双标平均；逐键未公布→自测审计代偿）
- DEV-22 owner 噪声普查：effective_date 3/22（train[15] 月份差一位实锤、train[9] 金标日期全文不存在、train[3] 签名 vs 散文二选一）、party Canonical 化判断层、term decoy 判断 1-2 例 → 参考正确率天花板 date≈0.86、party≈0.6-0.7
- 预期 v12 认证范围：{effective_date, jurisdiction, term}（party 预期收缩移出，由参考两半 <0.8 判据确认）

## v12 预注册设计草案（待用户 GO）
- 划分：train 254 篇（MD5 序）= 头部 60 篇构建区（DEV-22 挖约定/取值表 + demos 4 + MINE-9 + VALIDATE-9 + 备用 16）+ 尾部 20 篇（rows 234-253）= **gate**；dev-0 83 篇全烧（探针 30 + 盲审），只留作透明性附表。
- 判决：gate 20 篇均 − t(0.95,19)·SD/√20 ≥ 0.85（认证范围按参考两半实测收缩）；次判决 = 盲审不一致单元剔除后重算。
- 强制规则（五域链移植教训）：后缀查表/双下划线塌缩（机械）；decoy 存在性判决规则成文；日期优先散文 "effective/dated this" 句、签名日期仅当散文缺位（train[3]/[0] 约定）；term 排除他义务时长；取值表/规则仅 train 头部来源。
- 成本：构建区调用 ~60×(1+3×3)≈600 次 + gate 20×7≈140 次 GLM API；零 GPU。
- 外部锚（G5）：Kleister-NDA 有公开榜单（GEval F1 口径，已发表系统 F1≈0.75-0.8 一带），案例报告可对标（口径换算需说明：我方 = 篇均严格键正确率 LB，非 F1）。
- 许可披露：仓库无 LICENSE（EDGAR 公开文本 + Applica 研究用途发布，论文中如实披露）。

## burn 台账
dev-0 idx 0-9（探针#1）、10-19（探针#2）、20-29（探针#3）、0-82 全部（S2/S3 盲审读金标）→ 永不入 v12 门。
文件：screen_S1S2S3.json、probe_kleister_raw.jsonl/_result.json、probe2_*、probe3_*、convention_rules.py、convention_rules2.py、SCREENING_PROTOCOL.md、AMENDMENT 1/2/3。
