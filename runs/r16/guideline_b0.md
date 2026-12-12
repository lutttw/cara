# 科学文献摘要 · 实体标注指南（C1-SciERC 迁移版 v1.0）

## 1. 任务
从 AI/自然语言处理领域的论文摘要（英文）中抽取**科学信息实体**，按行格式输出。

## 2. 实体类型定义
| 类型 | 定义 | 例 |
|---|---|---|
| Task | 需要解决的研究任务/问题（如某类识别、某类生成、某项检测） | “named entity recognition” |
| Method | 提出或使用的模型、算法、方法、系统 | “a neural reranking model” |
| Metric | 评价指标或量化结果（准确率、F1、提升百分点等） | “92.3%”, “F1 score” |
| Material | 实验使用的数据集、语料、资源 | “the Penn Treebank” |
| OtherScientificTerm | 其他科学术语（技术概念、特征、现象，不属于前四类） | “dynamic programming” |
| Generic | 泛指性指代（this method、such approaches 等泛称） | “our approach” |

## 3. 输出格式（每行一条记录，只输出实体行；不要解释，不要输出其他内容）
实体行：E|类型|文本

示例：
E|Task|dependency parsing
E|Method|a transition-based parser

要求：
- 文本摘录原文中的连续短语，保持原文用词与拼写
- 只输出摘要中明确出现的实体；不要发明摘要中不存在的短语
- 同一实体多次出现只输出一次
- 不要把整句、从句或动宾结构整体当实体；实体是名词性短语

## 4. 标注流程
逐句阅读全文 → 识别实体 → 按行输出。
